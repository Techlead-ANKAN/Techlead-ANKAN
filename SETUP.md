# Installation

1. Back up your existing profile repository `Techlead-ANKAN/Techlead-ANKAN`.
2. Extract the ZIP. Copy README.md, assets, scripts and .github into the root of that repository (include the hidden .github folder). Commit to its default branch. SETUP.md is optional.
3. On GitHub, open Actions and enable workflows if prompted. Select **Refresh profile assets**, then **Run workflow** on the default branch. Repository settings must permit the workflow's contents: write permission and direct pushes; branch protection may require an alternative branch or PR workflow.
4. After a successful run, the local placeholder cards are replaced with public repository metrics and the personal contribution snake. The workflow refreshes weekly. If it fails, inspect the Actions log; the last successful assets remain in the repository.

## Design and maintenance

Static SVG assets are original, self-contained and use system fonts. The dark cards are intentionally dark in either GitHub theme; normal Markdown follows the user's theme. Social badges are the only external runtime image dependency (Shields.io). If badges fail, replace them with plain links. The workflow uses GitHub's public repository API and Platane/snk; no personal token or paid service is required for the intended public-repository setup. Public repository metrics exclude private activity. The snake's visible contributions depend on the generator's access and GitHub visibility settings. The workflow commits only changed assets. Review third-party action versions and pin to reviewed commit SHAs for stronger supply-chain security.

The skills list is drawn from your original README, not independently verified; remove any unfamiliar technologies. FastAPI is not claimed as an established skill. No project listings, placeholder achievements, or fabricated statistics are included. The package has not been deployed or tested on live GitHub.
