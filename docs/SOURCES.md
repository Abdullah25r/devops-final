# Primary references

Implementation checked against these official/project-maintained references during preparation. The supplied exam PDF is the authority for the assessment requirements; it remains a separate user-provided file.

- [Docker Engine on Ubuntu](https://docs.docker.com/engine/install/ubuntu/): repository installation and Compose plugin.
- [Compose startup order](https://docs.docker.com/compose/how-tos/startup-order/): readiness and `service_healthy` dependencies.
- [Compose services reference](https://docs.docker.com/reference/compose-file/services/): ports, health checks, environment and networking.
- [Docker volumes](https://docs.docker.com/engine/storage/volumes/): volume lifecycle and persistence.
- [Official PostgreSQL container source](https://github.com/docker-library/postgres): image initialization/data directory behavior.
- [ALB target group attributes](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/edit-target-group-attributes.html): cookie stickiness and its limitations.
- [Attach a Load Balancer to an ASG](https://docs.aws.amazon.com/autoscaling/ec2/userguide/attach-load-balancer-asg.html).
- [ASG health-check grace period](https://docs.aws.amazon.com/autoscaling/ec2/userguide/health-check-grace-period.html).
- [CloudFormation AutoScalingGroup](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-autoscaling-autoscalinggroup.html).
- [CloudFormation launch template](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-ec2-launchtemplate.html).
- [Canonical Ubuntu AMIs for CloudFormation](https://documentation.ubuntu.com/aws/aws-how-to/instances/build-cloudformation-templates/).
- [SSM GetParameter](https://docs.aws.amazon.com/systems-manager/latest/APIReference/API_GetParameter.html): retrieving a SecureString with decryption.
- [AWS CLI installation](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html).
- [Selenium getting started](https://www.selenium.dev/documentation/webdriver/getting_started/).
- [Selenium Manager](https://www.selenium.dev/documentation/selenium_manager/).
- [connect-pg-simple](https://github.com/voxpelli/node-connect-pg-simple): PostgreSQL session store and session table.

Validation-only tooling used in the preparation workspace, if described in `VERIFICATION.md`, is not an application dependency and is not included in the deployment images.
