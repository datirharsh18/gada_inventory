# Contributing to Gada Inventory

## Development workflow

Create a feature branch from develop before making changes.

```bash
git switch develop
git pull --ff-only origin develop
git switch -c feature/your-feature-name
```

## Making commits

Stage your changes and create a descriptive commit.

```bash
git add <files>
git commit -m "Describe your change"
```

## Pushing changes

Push your feature branch to GitHub.

```bash
git push -u origin feature/your-feature-name
```

## Pull requests

Create a Pull Request targeting the develop branch. Include a clear description, testing information, and relevant screenshots.
