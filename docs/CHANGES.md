# Changes from the uploaded store

## Application fixes

- Replaced the cloud-only database configuration with standard PostgreSQL environment variables suitable for Compose. External database URLs remain supported explicitly; the lab stack uses its container database.
- Added the SQL schema for categories, products, admins, customers, orders, order items, comments, sessions and persistence evidence.
- Added transactional startup initialization, eight local-image demo products, and an admin initialized from generated credentials. Startup does not overwrite an existing admin or a populated catalogue.
- Replaced native bcrypt with compatible bcryptjs hashing to simplify image builds. Existing bcrypt hashes can still be checked; no existing Neon data is imported by this package.
- Removed unused, broken Cloudinary backend helper files that mixed CommonJS with ES modules. The frontend's optional Cloudinary upload remains available; it is not needed for the lab.
- Protected admin data and product modification endpoints with server-side authentication. Login regenerates/saves the session, and logout clears the correct cookie.
- Stored Express sessions in PostgreSQL rather than process memory. Configured HTTP lab cookies and the same-origin frontend/API path.
- Added live database readiness checks and graceful API shutdown handling.
- Validated product prices, categories, images and review text. Limited request body size and avoided returning raw database errors.
- Fixed checkout's payment-method/status field mismatch. Checkout now uses server-side product prices, a database transaction, valid quantities, separate payment fields and a pending initial status.
- Normalized cart `id`/`product_id` so different product details no longer merge into one cart item. Browser cart restoration happens before the persistence effect can overwrite it.
- Fixed the admin category name mismatch, product list keys, nullable discount handling, local image paths and React effect dependencies.
- Made admin order IDs render correctly for the new integer PostgreSQL keys; retained order history when a product deletion would violate its foreign key.
- Added stable selectors for Selenium without redesigning the interface. New products can use an existing local asset path or image URL, so image creation does not require Cloudinary credentials.

- Removed three unreferenced oversized carousel JPGs from the working copy; every referenced product/testimonial image remains. This reduces build context and archive size without changing the active carousel.

## Deployment additions

- API Dockerfile and multi-stage frontend Dockerfile, with non-root runtime users.
- Nginx SPA fallback and same-origin `/api` reverse proxy.
- Three-service Compose stack, explicit named volume, private bridge network, log rotation, restart policies and health-based startup.
- `.env.example`, generated local secrets and exclusion rules; original `.env` files are not included.
- Cross-platform Python lifecycle, persistence, evidence and release scripts.
- Official-repository Ubuntu Docker installer.
- Private image/source release export with SHA-256 verification.
- CloudFormation network, ALB, two-instance ASG, launch template, IAM/SSM bootstrap, startup signalling and CPU policy.
- Local-to-cloud guide, exam mapping, Linux commands, scaling demonstrations, cleanup and viva explanations.
- Actual Selenium browser test, API integration test, cookie-free load balancer probe and optional CI workflow.

## Deliberate scope

The existing UI and unrelated pages remain. This is an academic deployment of the project, with synthetic sample data. It does not include a real payment gateway, import your old database, provision a production domain/certificate, or replicate separate EC2 database volumes. Those features are outside the supplied practical requirements.
