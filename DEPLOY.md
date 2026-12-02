# Deploy ASTRA on Google Cloud Run

Use the same billing-enabled educational project that successfully invoked Gemini. The application is a Python HTTP service, not a static website. GitHub Pages can host project documentation but cannot run this backend.

## 1. Prerequisites

Install Google Cloud CLI and log in using `gcloud auth login`. Verify the intended project and billing account in Google Cloud Console. Set project-level billing alerts before making the service public. Alerts are not hard limits and billing may be delayed.

In your local ASTRA repository, confirm the expanded airport catalog is present and run the tests. Never upload `.env` or a service account key. The supplied Docker and Cloud Build ignore files exclude common credential filenames; check the repository and uploaded source yourself as well.

## 2. Enable services and create an identity

Run in the project root. Substitute your authorized project ID, not a billing-account ID.

```bash
PROJECT=YOUR_PROJECT_ID
REGION=us-east1
gcloud config set project "$PROJECT"
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com aiplatform.googleapis.com iam.googleapis.com --project="$PROJECT"
gcloud iam service-accounts create astra-runtime --display-name="ASTRA runtime" --project="$PROJECT"
SA="astra-runtime@$PROJECT.iam.gserviceaccount.com"
gcloud projects add-iam-policy-binding "$PROJECT" --member="serviceAccount:$SA" --role=roles/aiplatform.user
gcloud projects add-iam-policy-binding "$PROJECT" --member="serviceAccount:$SA" --role=roles/serviceusage.serviceUsageConsumer
```

If the service account already exists, reuse it. If school IAM policy prevents an operation, ask the hackathon administrator rather than creating or uploading a personal credential key. Cloud Build may require additional documented build permissions for the build service account; grant only necessary roles.

## 3. Deploy privately first

```bash
gcloud run deploy astra --source . --project="$PROJECT" --region="$REGION" --service-account="$SA" --no-allow-unauthenticated --memory=1Gi --cpu=1 --concurrency=1 --max-instances=1 --min-instances=0 --timeout=600 --set-env-vars="ASTRA_VERTEX_PROJECT=$PROJECT,ASTRA_MAX_GEMINI_CALLS=24"
URL=$(gcloud run services describe astra --project="$PROJECT" --region="$REGION" --format='value(status.url)')
printf '%s\n' "$URL"
gcloud run services update astra --project="$PROJECT" --region="$REGION" --update-env-vars="ASTRA_PUBLIC_ORIGIN=$URL"
```

The first revision binds to Cloud Run's assigned PORT but deliberately rejects application requests until its exact HTTPS origin is set. The runtime uses the attached service account via the Google metadata server; it does not use a local gcloud credential file.

## 4. Make the configured application public

```bash
gcloud run services add-iam-policy-binding astra --project="$PROJECT" --region="$REGION" --member=allUsers --role=roles/run.invoker
```

Open the returned `https://...run.app` URL in an incognito browser. Verify loading, map interactions, the Milton example, catalog-only planning, a live Gemini analysis and PDF export. Confirm research sources and that the Model Report labels any fallback correctly. Save a JSON export of a successful run and record the exact date and model. Update the README with the verified URL. If organization policy blocks public access, contact the event administrator promptly.

## 5. Spending and shutdown

The deployment uses one instance, one concurrent request and zero minimum instances. The app counts actual attempted Gemini HTTP calls and blocks new provider calls after 24 per running process; cache hits do not consume calls. This allowance resets on process restart or new revision. Neither the allowance nor the Cloud Run instance setting is a hard account-wide dollar cap. Cloud Build, storage, compute and grounding may be billable independently. Monitor billing reports and your credit balance.

To temporarily disable new Gemini requests while leaving catalog-only planning available:

```bash
gcloud run services update astra --project="$PROJECT" --region="$REGION" --update-env-vars=ASTRA_MAX_GEMINI_CALLS=0
```

After the competition, delete the Cloud Run service if no longer needed and review retained build artifacts and other resources for charges. Save the final GitHub release before deleting anything.

Official docs: https://docs.cloud.google.com/run/docs/deploying-source-code and https://docs.cloud.google.com/run/docs/securing/service-identity.

## v4 final release

No new public-data import is required. Use the existing airport and county map references. Keep `.env`, personal credentials, and local research cache out of deployment. Preserve the service identity and origin settings; smoke-test Gemini and PDF after deployment.
