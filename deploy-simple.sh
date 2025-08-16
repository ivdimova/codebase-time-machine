#!/bin/bash
# Simple Cloud Run deployment using Cloud Build (no local Docker needed)

set -e

PROJECT_ID=${1:-""}
OPENAI_KEY=${2:-""}
SERVICE_NAME="codebase-time-machine"
REGION="us-central1"

if [ -z "$PROJECT_ID" ]; then
    echo "❌ Usage: ./deploy-simple.sh YOUR_PROJECT_ID [OPENAI_API_KEY]"
    echo "📝 Example: ./deploy-simple.sh my-project sk-..."
    exit 1
fi

echo "🕐 Deploying Codebase Time Machine to Cloud Run..."
echo "📋 Project: $PROJECT_ID"
echo "🌍 Region: $REGION"
echo "☁️ Using Cloud Build (no local Docker needed)"

# Set project
gcloud config set project $PROJECT_ID

# Enable APIs
echo "🔌 Enabling APIs..."
gcloud services enable cloudbuild.googleapis.com run.googleapis.com containerregistry.googleapis.com

# Deploy using Cloud Build + Cloud Run
echo "🚀 Building and deploying..."

# Check if OPENAI_API_KEY is provided
FINAL_OPENAI_KEY="${OPENAI_KEY:-$OPENAI_API_KEY}"

if [ -n "$FINAL_OPENAI_KEY" ]; then
    echo "🔑 Setting OpenAI API key as environment variable..."
    gcloud run deploy $SERVICE_NAME \
      --source . \
      --region $REGION \
      --allow-unauthenticated \
      --port 8501 \
      --memory 2Gi \
      --cpu 2 \
      --max-instances 10 \
      --timeout 3600 \
      --set-env-vars "OPENAI_API_KEY=$FINAL_OPENAI_KEY"
else
    echo "⚠️ No OPENAI_API_KEY found - deploying without AI enhancement"
    gcloud run deploy $SERVICE_NAME \
      --source . \
      --region $REGION \
      --allow-unauthenticated \
      --port 8501 \
      --memory 2Gi \
      --cpu 2 \
      --max-instances 10 \
      --timeout 3600
fi

# Get URL
SERVICE_URL=$(gcloud run services describe $SERVICE_NAME --region $REGION --format 'value(status.url)')

echo ""
echo "✅ Deployment complete!"
echo "🌐 Live at: $SERVICE_URL"