# ZenSearch

## Dependencies

- [Docker/Docker Desktop](https://www.docker.com/)
- [Node](https://nodejs.org/en)
- [Yarn](https://classic.yarnpkg.com/lang/en/docs/install/#mac-stable)

## Setup

1. Follow [CLI installation](#cli-installation) below to install CLI.
2. Follow [dotenvenc setup and password](#dotenvenc-setup-and-password) below to setup dotenvenc.
3. Boot the app: `./scripts/run.sh`. This will take a while the first time, as it needs to build Docker images and seed a bunch of data into the database

### CLI Installation

Install the ZenSearch CLI

Either

```bash
(cd cli && pip install .)
```

or

```bash
pip install "git+https://github.com/zensearch-jobs/app.git#egg=cli&subdirectory=cli"
```

The second method requires an ssh key on github. If this fails, go to [Adding a new SSH key to your GitHub account](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/adding-a-new-ssh-key-to-your-github-account).

### dotenvenc setup and password

The [dotenvenc](https://github.com/tka85/dotenvenc) module is used for encrypting environment variables. It will be run for you in various scripts and the CLI using `npx`.

For it to work, you need to get the password and add it to your shell config
`export DOTENVENC_PASS=<password>`

## Resolving Known Issues

### Alternative CLI Installation with pipx

While trying to install the CLI, you may get an error that looks something like this:

```shell
error: externally-managed-environment

× This environment is externally managed
╰─> To install Python packages system-wide, try brew install
    xyz, where xyz is the package you are trying to
    install.
```

The error will suggest using `pipx` instead. Follow the instructions from the error, then follow the CLI Installation instructions using `pipx install` instead of `pip install`.

### Yarn Network Error

Sometimes, when running the run script, you might get a network error from `yarn`. If this happens, edit line 10 of `app/frontend/Dockerfile` to read:

```docker
RUN yarn install --network-timeout 100000
```
