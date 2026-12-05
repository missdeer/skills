---
name: pkg-go-dev
description: Query Go package and module documentation from pkg.go.dev's official v1beta REST API. ALWAYS prefer this skill over `go doc`, `go list -m -versions`, `go list -m`, or scraping pkg.go.dev HTML when the target is a published module on pkg.go.dev (`go doc` is only correct for code in the local working tree or local module cache). Use when the user asks to look up a Go package's docs, synopsis, exported symbols, available versions, latest version, imports, importers, vulnerabilities/CVEs, or to search pkg.go.dev. Triggers on requests like "find the latest version of X", "what versions of github.com/... exist", "show the symbols in package Y", "show docs / godoc / godoc.org / pkg.go.dev for Z", "search Go packages for Z", "what vulnerabilities affect module M", "who imports package P". Covers all of github.com/*, golang.org/x/*, standard library, and any other module indexed by pkg.go.dev.
license: MIT
metadata:
  version: "1.0.0"
---

# pkg.go.dev REST API

Official spec: <https://pkg.go.dev/v1beta/openapi.yaml> · Blog: <https://go.dev/blog/pkgsite-api>

Base URL: `https://pkg.go.dev/v1beta` — all endpoints are stateless `GET`s and return JSON. Backward compatibility is maintained.

## When to use

Use this skill whenever you need authoritative information about a Go module/package from pkg.go.dev: docs, synopsis, latest/historical versions, exported symbols, imports, importers, vulnerabilities, or full-text search. Do NOT scrape the HTML pages — call the API.

## Helper

Run `bash <skill-dir>/scripts/pkggo.sh --help` for commands and query flags. The helper formats JSON when `jq` is available.

Versions default to the latest tag; explicit versions accept tags, branches or `latest`. Use `module=` when a package is ambiguous across modules. `goos=` and `goarch=` select the build context. Response fields such as docs, imports and licenses are opt-in.

## Response shapes (key fields)

- **Package**: `modulePath`, `version`, `path`, `name`, `synopsis`, `isLatest`, `isStandardLibrary`, `goos`, `goarch`, `docs`, `imports[]`, `licenses[]`.
- **Module**: `path`, `version`, `commitTime`, `repoUrl`, `hasGoMod`, `goModContents`, `isLatest`, `licenses[]`, `readme{filepath,contents}`.
- **PaginatedResponse**: `items[]`, `total`, `nextPageToken`.
- **Symbol** (in symbols endpoint items): `name`, `kind`, `parent`, `synopsis`.
- **ModuleVersion** (in versions endpoint items): `modulePath`, `version`, `commitTime`, `deprecated`, `deprecationReason`, `retracted`, `retractionReason`, `latestVersion`.
- **Vulnerability**: `id`, `summary`, `details`, `fixedVersion`.
- **Error**: `code`, `message`, `candidates[]` (when path is ambiguous), `fixes[]`.

## Notes

- The API is **precision-first**: when a path could belong to multiple modules, it returns an error with `candidates`. Re-issue the request with the explicit `module=` query param.
- Branch versions (`?version=master`) auto-resolve to a pseudo-version string in the response.
- Pagination: keep calling with `token=<nextPageToken>` until the field is absent/empty.
- For non-200 responses, parse the `Error` schema rather than treating the body as the success shape.
- Do not invent endpoints; use the helper or official OpenAPI spec.
