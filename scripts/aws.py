"""Package deployment to your AWS account. Requires AWS CLI v2 and configured credentials."""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from common import ROOT, now, read_env, require, run, setup, write_report

def aws(region, *args, capture=True, check=True):
    return run(["aws", *args, "--region", region, "--no-cli-pager", "--output", "json"], capture=capture, check=check)

def data(region, *args):
    value = aws(region, *args).stdout.strip()
    return json.loads(value) if value else {}

def outputs(region, stack):
    item = data(region, "cloudformation", "describe-stacks", "--stack-name", stack)["Stacks"][0]
    return item, {value["OutputKey"]: value["OutputValue"] for value in item.get("Outputs", [])}

def deploy(args):
    env = setup()
    if env.get("SESSION_COOKIE_SECURE") != "false":
        raise RuntimeError("The provided lab template serves HTTP. Use SESSION_COOKIE_SECURE=false for this demo; see the HTTPS notes.")
    manifest_path = ROOT / "release/manifest.json"
    if not manifest_path.exists(): raise RuntimeError("First run: python scripts/run.py release")
    manifest = json.loads(manifest_path.read_text())
    archive = ROOT / "release" / manifest["archive"]
    if not archive.is_file(): raise RuntimeError("The release archive is missing. Rebuild the release.")
    import hashlib
    with archive.open("rb") as handle: actual = hashlib.file_digest(handle, "sha256").hexdigest()
    if actual != manifest["sha256"]: raise RuntimeError("Release checksum mismatch. Rebuild it before uploading.")
    account = data(args.region, "sts", "get-caller-identity")["Account"]
    existing = aws(args.region, "cloudformation", "describe-stacks", "--stack-name", args.stack, check=False)
    if existing.returncode == 0 and not args.update:
        raise RuntimeError("This stack exists. Inspect its data first; use --update only when you intend to replace lab instances.")
    if existing.returncode and "does not exist" not in (existing.stderr or ""):
        raise RuntimeError(existing.stderr.strip() or "Could not check whether the stack exists.")
    data(args.region, "cloudformation", "validate-template", "--template-body", "file://" + (ROOT / "infra/aws-stack.yaml").as_posix())
    bucket = f"timepods-{account}-{args.region}-{args.stack}"[:63].rstrip("-")
    key = f"releases/{manifest['sha256']}/timepods-release.tar.gz"
    parameter = f"/{args.stack}/environment"
    state = {"region": args.region, "stack": args.stack, "bucket": bucket, "artifact_key": key,
        "environment_parameter": parameter, "release_sha256": manifest["sha256"], "updated": now()}
    (ROOT / "release/aws-state.json").write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    head = aws(args.region, "s3api", "head-bucket", "--bucket", bucket, "--expected-bucket-owner", account, check=False)
    if head.returncode:
        command = ["s3api", "create-bucket", "--bucket", bucket]
        if args.region != "us-east-1": command += ["--create-bucket-configuration", f"LocationConstraint={args.region}"]
        aws(args.region, *command)
    aws(args.region, "s3api", "put-public-access-block", "--bucket", bucket,
        "--public-access-block-configuration", "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true")
    aws(args.region, "s3api", "put-bucket-encryption", "--bucket", bucket,
        "--server-side-encryption-configuration", '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}')
    aws(args.region, "s3", "cp", str(archive), f"s3://{bucket}/{key}", capture=False)
    # Pass secrets in a private temporary request file, never command-line values.
    cloud_env = dict(env, HTTP_PORT="8080")
    private_request = {"Name": parameter, "Type": "SecureString", "Overwrite": True,
        "Value": "\n".join(f"{key}={value}" for key, value in cloud_env.items()) + "\n"}
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".json", delete=False) as handle:
            temp_path = Path(handle.name)
            json.dump(private_request, handle)
        if os.name != "nt": temp_path.chmod(0o600)
        aws(args.region, "ssm", "put-parameter", "--cli-input-json", "file://" + temp_path.as_posix())
    finally:
        if temp_path: temp_path.unlink(missing_ok=True)
    aws(args.region, "cloudformation", "deploy", "--template-file", str(ROOT / "infra/aws-stack.yaml"),
        "--stack-name", args.stack, "--capabilities", "CAPABILITY_IAM", "--no-fail-on-empty-changeset",
        "--parameter-overrides", f"ArtifactBucket={bucket}", f"ArtifactKey={key}",
        f"ReleaseSha256={manifest['sha256']}", f"EnvironmentParameter={parameter}",
        f"InstanceType={args.instance_type}", f"AllowedWebCIDR={args.allowed_web_cidr}",
        "--tags", "Project=timepods-devops", capture=False)
    print("Stack is ready. The creation policy waited for both instances to finish bootstrapping.")
    status(args)

def status(args):
    stack, values = outputs(args.region, args.stack)
    if "AutoScalingGroupName" not in values: raise RuntimeError(f"Stack state is {stack['StackStatus']}; inspect CloudFormation Events.")
    groups = data(args.region, "autoscaling", "describe-auto-scaling-groups", "--auto-scaling-group-names", values["AutoScalingGroupName"])
    targets = data(args.region, "elbv2", "describe-target-health", "--target-group-arn", values["TargetGroupArn"])
    report = {"timestamp": now(), "stack_status": stack["StackStatus"], "outputs": values,
        "auto_scaling": groups["AutoScalingGroups"], "target_health": targets["TargetHealthDescriptions"]}
    write_report("aws-status.json", report)
    print("Application:", values["ApplicationURL"])
    for target in report["target_health"]:
        print(target["Target"]["Id"], target["TargetHealth"]["State"])
    print("ASG:", values["AutoScalingGroupName"])
    print("Run Selenium on your laptop using the Application URL above.")

def scale(args):
    if args.count not in (2, 3): raise RuntimeError("This lab keeps at least two instances and allows at most three.")
    _, values = outputs(args.region, args.stack)
    aws(args.region, "autoscaling", "set-desired-capacity", "--auto-scaling-group-name", values["AutoScalingGroupName"],
        "--desired-capacity", str(args.count))
    print(f"Requested {args.count} instances. Wait for their target health to become healthy, then run status.")
    print("The separate CPU target-tracking policy can also adjust capacity between 2 and 3.")

def delete(args):
    if not args.confirm_delete: raise RuntimeError("Deletion removes EC2 hosts and their instance-local data. Add --confirm-delete after exporting required evidence/data.")
    state_path = ROOT / "release/aws-state.json"
    if not state_path.exists(): raise RuntimeError("Missing release/aws-state.json. Use the manual cleanup instructions in docs/LOCAL_TO_AWS.md.")
    state = json.loads(state_path.read_text())
    if state["stack"] != args.stack or state["region"] != args.region: raise RuntimeError("The saved state belongs to a different stack or region.")
    aws(args.region, "cloudformation", "delete-stack", "--stack-name", args.stack)
    aws(args.region, "cloudformation", "wait", "stack-delete-complete", "--stack-name", args.stack, capture=False)
    aws(args.region, "s3", "rm", f"s3://{state['bucket']}/releases/", "--recursive", capture=False)
    # rb fails safely if unrelated files were added to the task bucket.
    aws(args.region, "s3", "rb", f"s3://{state['bucket']}", capture=False)
    aws(args.region, "ssm", "delete-parameter", "--name", state["environment_parameter"])
    state_path.unlink()
    print("Deleted this task's stack, release bucket and environment parameter.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["plan", "deploy", "status", "scale", "delete"])
    parser.add_argument("--region", default=os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION"))
    parser.add_argument("--stack", default="timepods-exam")
    parser.add_argument("--instance-type", default="t3.small")
    parser.add_argument("--allowed-web-cidr", default="0.0.0.0/0")
    parser.add_argument("--count", type=int, default=3)
    parser.add_argument("--update", action="store_true")
    parser.add_argument("--confirm-delete", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,25}", args.stack): raise RuntimeError("Use a lowercase stack name up to 26 characters.")
    if args.command == "plan":
        print("Creates: isolated VPC, 2 public subnets/AZs, ALB, target group, launch template, ASG min/desired=2 max=3,")
        print("CPU target tracking, 2 Ubuntu EC2 hosts, IAM instance role, private release bucket and SecureString environment.")
        print("Each EC2 runs web + API + PostgreSQL and a named volume. Database records are local to each host.")
        print("Region:", args.region or "supply --region", "Instance type:", args.instance_type)
        print("Deploy creates billable AWS resources. This command creates nothing.")
        return
    require("aws")
    if not args.region:
        configured = run(["aws", "configure", "get", "region"], capture=True, check=False)
        args.region = configured.stdout.strip()
    if not args.region: raise RuntimeError("Supply --region, for example the region you already use in AWS.")
    {"deploy": deploy, "status": status, "scale": scale, "delete": delete}[args.command](args)

if __name__ == "__main__":
    try: main()
    except (RuntimeError, OSError, KeyError, subprocess.CalledProcessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        if isinstance(error, subprocess.CalledProcessError) and error.stderr: print(error.stderr, file=sys.stderr)
        sys.exit(1)
