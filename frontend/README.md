# Frontend

## Intro

This subdirectory contains all the frontend code for the app, which is [NextJS](https://nextjs.org/) with a bunch of miscellaneous tooling:

- [shadcn](https://ui.shadcn.com/) for components
- [tanstack-query](https://tanstack.com/query/latest) for data fetching and synchronization
- [Zustand](https://github.com/pmndrs/zustand) for state management when it's absolutely necessary
- [Tailwind](https://tailwindcss.com/) for CSS

## Setup

- `cd frontend`
- Install and manage node versions via nvm
  - Install nvm - use the command below (or find latest command [here](https://github.com/nvm-sh/nvm#installing-and-updating))
    - `wget -qO- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.3/install.sh | bash`
  - `more .nvmrc | nvm install`
  - `nvm use`
- install dependencies
  - `yarn install`

## Linting, Typescript, and Testing

We're using Eslint for linting, and you can run the linters with `zcli lint`. This will run Prettier (code formatter) and Eslint.

To compile the Typescript, use `npx tsc`.
