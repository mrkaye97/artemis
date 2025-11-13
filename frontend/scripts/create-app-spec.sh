#! /bin/bash

set -eo pipefail

cat << EOF > app-spec.yaml
alerts:
  - rule: DEPLOYMENT_FAILED
  - rule: DOMAIN_FAILED
domains:
  - domain: zensearch.jobs
    type: PRIMARY
envs:
EOF

# Read the output of your command directly
while IFS='=' read -r key value; do
    cat << EOF >> app-spec.yaml
  - key: $key
    scope: RUN_AND_BUILD_TIME
    value: $value
EOF
done < <(npx @tka85/dotenvenc -d -i config/.env.enc.prod)


cat << EOF >> app-spec.yaml
features:
  - buildpack-stack=ubuntu-22
ingress:
  rules:
    - component:
        name: frontend
      match:
        path:
          prefix: /
name: frontend
region: nyc
services:
- build_command: yarn build
  environment_slug: node-js
  github:
    branch: main
    repo: zensearch-jobs/app
  http_port: 3000
  instance_count: 1
  instance_size_slug: apps-s-1vcpu-1gb-fixed
  name: frontend
  source_dir: frontend/
  run_command: yarn start
EOF
