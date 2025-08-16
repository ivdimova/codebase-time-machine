#!/bin/bash
# Deploy Codebase Time Machine to Google Cloud Run

set -e

# Configuration
PROJECT_ID=${1:-""}
SERVICE_NAME="codebase-time-machine"
REGION="us-central1"
IMAGE_NAME="gcr.io/$PROJECT_ID/$SERVICE_NAME"

# Check if project ID is provided
if [ -z "$PROJECT_ID" ]; then
    echo "❌ Usage: ./deploy-cloudrun.sh YOUR_PROJECT_ID"
    echo "📋 Example: ./deploy-cloudrun.sh my-gcp-project"
    exit 1
fi

echo "🕐 Deploying Codebase Time Machine to Cloud Run..."
echo "📋 Project ID: $PROJECT_ID"
echo "🌍 Region: $REGION"
echo "🐳 Image: $IMAGE_NAME"

# Check if gcloud is installed and authenticated
if ! command -v gcloud &> /dev/null; then
    echo "❌ gcloud CLI is not installed. Please install it first:"
    echo "https://cloud.google.com/sdk/docs/install"
    exit 1
fi

# Check if Docker is running
if ! docker info &> /dev/null; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Set project
echo "🔧 Setting project..."
gcloud config set project $PROJECT_ID

# Enable required APIs
echo "🔌 Enabling required APIs..."
gcloud services enable cloudbuild.googleapis.com --quiet
gcloud services enable run.googleapis.com --quiet
gcloud services enable containerregistry.googleapis.com --quiet

# Configure Docker for GCP
echo "🔑 Configuring Docker authentication..."
gcloud auth configure-docker --quiet

# Build and push the container
echo "🏗️ Building container image..."
docker build -t $IMAGE_NAME .

echo "📤 Pushing to Container Registry..."
docker push $IMAGE_NAME

# Deploy to Cloud Run
echo "🚀 Deploying to Cloud Run..."
gcloud run deploy $SERVICE_NAME \
  --image $IMAGE_NAME \
  --platform managed \
  --region $REGION \
  --allow-unauthenticated \
  --port 8501 \
  --memory 2Gi \
  --cpu 2 \
  --max-instances 10 \
  --concurrency 80 \
  --timeout 3600 \
  --set-env-vars "STREAMLIT_SERVER_PORT=8501,STREAMLIT_SERVER_ADDRESS=0.0.0.0,STREAMLIT_SERVER_HEADLESS=true"

# Get the service URL
echo "🔍 Getting service URL..."
SERVICE_URL=$(gcloud run services describe $SERVICE_NAME --region $REGION --format 'value(status.url)')

echo ""
echo "✅ Deployment complete!"
echo "🌐 Your Codebase Time Machine is live at:"
echo "   $SERVICE_URL"
echo ""
echo "🔧 To add environment variables (like OpenAI API key):"
echo "   gcloud run services update $SERVICE_NAME --region $REGION --set-env-vars OPENAI_API_KEY=your_key_here"
echo ""
echo "📊 To view logs:"
echo "   gcloud logs tail --follow --service $SERVICE_NAME"
echo ""
echo "🗑️ To delete the service:"
echo "   gcloud run services delete $SERVICE_NAME --region $REGION"