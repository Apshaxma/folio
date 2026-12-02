# Release decision

**Approve a supervised local portfolio demonstration. Hold public deployment.** The service is useful for inspecting retrieved evidence across three ranking modes. On eight fresh workshop documents, the learned dense search found all required passages. The offline answerer passed six of thirteen strict checks and answered all three topic-related unknowns incorrectly.

|Gate|Evidence and disposition|
|---|---|
|Install and start|Python 3.12.15, frozen dependency lock, clean runtime environment, 11 ready demo documents. The default needs no model download or provider key after installation.|
|Application|37 tests passed, 91% statement coverage. Ruff and mypy passed. Headless-browser checks covered upload, citation expansion, comparison, deletion and mobile width.|
|Container|Digest-pinned base, hash-locked wheels, UID 10001. The built image indexed the corpus and returned the cited ferry departure over internal loopback with external networking disabled.|
|Security|Source and index admission limits, local documentation assets, direct loopback generation and parser diagnostic isolation are in place. The advisory and tracked-content scan outcomes and limits are in the independent audit.|
|Hosted workflow|Actionlint passed locally. The workflow installs the lock, checks types and lint, runs tests, evaluates the offline development split, scans, builds the image and checks a cited response. All hosted steps passed on the reviewed implementation, including 37 tests at 91.21% coverage. [GitHub Actions log](https://github.com/Apshaxma/rag-qa-system/actions/runs/46821485857)|
|Publication|The owner authorised publication of the review branch. [Draft PR #1](https://github.com/Apshaxma/rag-qa-system/pull/1) targets main. Merge, public deployment and assignment of a project license are separate owner decisions.|

For a walkthrough, open the [demo guide](DEMO_GUIDE.md). For scoring, results, failure cases and reproducibility, read the [independent audit](INDEPENDENT_AUDIT.md).
