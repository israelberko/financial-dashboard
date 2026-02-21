from setuptools import setup, find_packages

setup(
    name="personal-task-orchestrator",
    version="1.0.0",
    description="Smart local ingestion layer that transforms unstructured text into Jira / Google Tasks.",
    packages=find_packages(),
    python_requires=">=3.11",
    install_requires=[
        "boto3>=1.34.0",
        "botocore>=1.34.0",
        "keyboard>=0.13.5",
        "pyperclip>=1.8.2",
        "google-api-python-client>=2.120.0",
        "google-auth>=2.28.0",
        "google-auth-oauthlib>=1.2.0",
        "google-auth-httplib2>=0.2.0",
        "requests>=2.31.0",
        "PyYAML>=6.0.1",
    ],
    entry_points={
        "console_scripts": [
            "pto=main:main",
        ],
    },
)
