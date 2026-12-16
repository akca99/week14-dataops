#!/bin/sh

TOKEN_FILE="${GITHUB_TOKEN_FILE:-/run/github-auth/github_token}"

if [ ! -f "$TOKEN_FILE" ] || [ ! -s "$TOKEN_FILE" ] || [ ! -r "$TOKEN_FILE" ]; then
    exit 1
fi

case "$1" in
    *Username*)
        printf '%s\n' "x-access-token"
        ;;
    *Password*)
        cat "$TOKEN_FILE"
        ;;
    *)
        exit 1
        ;;
esac
