# Release decision

**Approve a supervised, local portfolio demonstration. Hold a public service release.**

The owner can reproduce an offline demo, inspect source locations, delete indexed data, compare learned rankers on CPU and explain failures with recorded per-question outputs. Lock-based installation, the Docker image, tests and browser flow were exercised locally.

For a portfolio walkthrough, start with DEMO_GUIDE.md. Show both a successful answer and a case that retrieved all necessary evidence but failed answer grading. Use the declared model and split when citing any score. The four-case local Ollama run did not meet the answer-quality criterion, so the extractive provider remains the demonstration default.

Before promoting the project to a hosted service, establish access control and resource budgets, verify isolation with actual principals, run the hosted CI workflow, smoke-test any enabled cloud adapters with authorized test data, and grade representative external documents independently. Treat every final-set result here as a consumed evaluation.
