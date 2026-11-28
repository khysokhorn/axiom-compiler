# Publishing Axiom to GitHub

This source snapshot can be published to a newly created empty public repository.

1. In GitHub, create a repository named `axiom-compiler` with visibility **Public**. Leave GitHub's README, .gitignore and license initializers unchecked; those files already exist here.
2. In the extracted project folder, run:

```bash
git init -b main
git add .
git commit -m "Publish Axiom experimental compiler v0.32"
git remote add origin https://github.com/YOUR_USERNAME/axiom-compiler.git
git push -u origin main
```

Alternatively, once the repository exists, the connected GitHub integration can commit the source files on your behalf.

**Licensing:** No license is included. A public GitHub repository is not automatically open source under a reuse-granting license.
