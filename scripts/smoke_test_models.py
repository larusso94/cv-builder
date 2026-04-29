"""
Smoke test for Azure OpenAI deployments.
Verifies that configured deployments respond correctly to a simple chat completion.

Usage:
    python scripts/smoke_test_models.py

Requires AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY,
AZURE_OPENAI_DEPLOYMENT_DEFAULT and AZURE_OPENAI_DEPLOYMENT_FAST in .env
"""

import os
from openai import AzureOpenAI
from dotenv import load_dotenv

load_dotenv()

# Azure OpenAI config — loaded from .env
AZURE_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-08-01-preview")

# Deployment names — read from .env, fallback to common defaults
DEPLOYMENTS = [
    d for d in [
        os.getenv("AZURE_OPENAI_DEPLOYMENT_FAST"),
        os.getenv("AZURE_OPENAI_DEPLOYMENT_DEFAULT"),
    ] if d
]

def test_model(client, deployment_name):
    """Test a deployment with a simple chat completion."""
    print(f"\n{'='*60}")
    print(f"Probando: {deployment_name}")
    print('='*60)
    
    try:
        response = client.chat.completions.create(
            model=deployment_name,
            messages=[
                {"role": "user", "content": "Hello! Please introduce yourself briefly."}
            ]
        )
        
        # Display results
        message = response.choices[0].message.content
        usage = response.usage
        finish_reason = response.choices[0].finish_reason

        print(f"\nModel response:")
        print(f'"{message}"')
        print(f"\nFinish reason: {finish_reason}")
        print(f"\nToken usage:")
        print(f"   - Prompt:     {usage.prompt_tokens}")
        print(f"   - Completion: {usage.completion_tokens}")
        print(f"   - Total:      {usage.total_tokens}")
        print(f"\nReported model: {response.model}")

    except Exception as e:
        print(f"\n❌ Error testing {deployment_name}:")
        print(f"   {str(e)}")

def main():
    """Run smoke tests against all configured deployments."""
    if not AZURE_ENDPOINT or not API_KEY:
        print("\u274c Set AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_API_KEY in .env")
        raise SystemExit(1)
    if not DEPLOYMENTS:
        print("\u274c No deployments configured. Set AZURE_OPENAI_DEPLOYMENT_DEFAULT or AZURE_OPENAI_DEPLOYMENT_FAST in .env")
        raise SystemExit(1)

    print("Azure OpenAI deployment smoke test")
    print(f"Endpoint: {AZURE_ENDPOINT}")
    print(f"Deployments: {', '.join(DEPLOYMENTS)}")

    # Create client
    client = AzureOpenAI(
        azure_endpoint=AZURE_ENDPOINT,
        api_key=API_KEY,
        api_version=API_VERSION
    )

    # Test all configured deployments
    for deployment in DEPLOYMENTS:
        test_model(client, deployment)

    print(f"\n{'='*60}")
    print("All tests completed")
    print('='*60)

if __name__ == "__main__":
    main()
