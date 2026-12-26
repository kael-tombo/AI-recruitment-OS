# ADR 0016 — Local checks use the runner image, not a registered runner

- Status: Proposed, the owner decides
- Date: 2026-12-26

## Context

This computer runs GitHub runners for two private repositories. They share a
privileged Docker, and their own configuration allows private repositories with
trusted authors only. This repository is public.

A pull request can change its own workflow, so it can ask for any runner that is
registered here. GitHub is set to ask for approval only from first-time contributors.
A second pull request from a stranger could then run code on this computer.

## Decision

`scripts/ci-local.sh` runs the same checks in a throwaway container made from the
runner image. It has no token, no Docker socket and no folder of the computer.
GitHub's own machines keep running the checks of pull requests.

## If a registered runner is wanted later

Make the repository private first. Failing that: require approval for all outside
contributors, and give the runner a Docker of its own.
