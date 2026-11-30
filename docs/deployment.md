# Deployment outline

## Frontend
Build the Vite app with `npm run build`. Deploy the `frontend` project to Vercel or equivalent. Configure `VITE_API_BASE_URL` to the public API base URL. Only public configuration belongs in frontend variables.

## Backend
Deploy Django to Render or equivalent. Set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false`, `DJANGO_ALLOWED_HOSTS`, database URL, CORS origins and secure cookie settings through the provider's secret/configuration interface. Run migrations as a controlled release step.

## Data services
Use managed PostgreSQL and Redis in production. Configure backups and test restoration. Use S3-compatible object storage for assets and packages.

## Before public launch
- HTTPS and security headers
- Production settings review
- CORS/CSRF review
- Database backup and restore test
- Error monitoring and structured logs
- Migration/rollback procedure
- Admin MFA or strong staff authentication policy
- Content-rights review
- Payment merchant verification and webhook testing
- Privacy notice, terms and data-retention policy
