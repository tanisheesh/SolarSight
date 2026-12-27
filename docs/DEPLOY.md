# Deploying SolarSight

A push to `main` updates the website and the API. For local use, see [SETUP.md](SETUP.md).

---

## 1. Overview

| Item | Value |
|---|---|
| Address | https://solarsight.tanisheesh.in |
| Host | Vercel, one project `solarsight` with two services (beta), set up in `vercel.json` |
| `web` | Next.js in `web/`, Node.js 24 |
| `api` | FastAPI through `server.py`, Python 3.12, stops after 120 seconds |
| Region | `bom1` (Mumbai) |
| DNS and TLS | GoDaddy CNAME `solarsight` to Vercel, certificate from Vercel |
| Headers | Content security policy in `web/next.config.ts`, the others in `vercel.json` |

---

## 2. Variables

| Variable | Sensitivity | Purpose |
|---|---|---|
| `GEE_PROJECT_ID` | Low | Google Cloud project |
| `GEE_SERVICE_ACCOUNT_KEY` | **Secret** | JSON text of the key. Stored as a sensitive variable, only for production |
| `NEXT_PUBLIC_APP_URL` | Public | Address in links and the sitemap |
| `INDEXNOW_KEY` | Low | The site publishes it by design. Also a repository variable on GitHub |

A changed variable takes effect after the next deployment. Previews have no key, so they show the saved area and
analyse OpenStreetMap roofs only.

---

## 3. First deployment

1. Import the repository on Vercel with the root directory left empty, and add the variables.
2. Run the scripts of the [setup toolkit](https://github.com/tanisheesh/setup-toolkit):

```powershell
..\setup-toolkit\scripts\setup-vercel-project.ps1 -Project "solarsight" -RepoPath . -Framework "services" -Region "bom1" -FunctionTimeout 120
..\setup-toolkit\scripts\setup-subdomain.ps1 -Subdomain "solarsight" -Platform Vercel -VercelProject "solarsight"
..\setup-toolkit\scripts\setup-search-indexing.ps1 -SiteUrl "https://solarsight.tanisheesh.in"
```

---

## 4. Check a deployment

```bash
curl -s https://solarsight.tanisheesh.in/api/health       # "status":"ok"
curl -s "https://solarsight.tanisheesh.in/api/analyze?west=80.04&south=12.82&east=80.05&north=12.826" | head -c 300
curl -s -o /dev/null -w "%{http_code}\n" https://solarsight.tanisheesh.in/no-such-page   # 404
```

---

## 5. Roll back

Open the project on Vercel, choose the last good deployment and select *Instant Rollback*. Then revert the commit on
`main` and write the reason into that pull request. Otherwise the next push ships the fault again.

---

## 6. When something is wrong

| Problem | What to do |
|---|---|
| The footer says that the service has a problem | Open `/api/health`. `earth_engine_key: missing` means a variable is not set |
| Analyses have a warning about Earth Engine | Check the key and the quota in the Google Cloud console |
| `Total bundle size exceeds the maximum` in a build | A new dependency is too large. The limit is 500 MB |
| The Earth Engine key has leaked | Delete it in the Google Cloud console, create a new one, replace it on Vercel, deploy again |

---

## 7. Releases

A `v*` tag creates a GitHub release. A DOI on Zenodo is permanent, so it is only created when the release workflow is
started by hand with `zenodo=true`. Before tagging, the version must be the same in `pyproject.toml`,
`src/solarsight/__init__.py`, `web/package.json` and `CITATION.cff`, and `CHANGELOG.md` needs an entry.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
