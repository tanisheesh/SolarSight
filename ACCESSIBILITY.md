# Accessibility Statement — SolarSight

This statement covers the website [solarsight.tanisheesh.in](https://solarsight.tanisheesh.in).

---

## Conformance Target

We aim to conform to **WCAG 2.1 Level AA** on all pages of the website.

---

## What Is Tested

Playwright and axe-core run in CI at 375 px and 1280 px. On the home, paper, privacy, terms and 404 pages and in
all nine views of the workspace, in light and dark mode, they check for violations of the WCAG 2.1 A and AA rules that
axe-core can detect. The form for a new area and the open details of a roof are checked too.

The browser in these tests is Chromium. Firefox, Safari and screen readers are not tested automatically.

---

## Built-In Practices

- Landmarks, one `h1` per page, and a link to skip to the content
- A visible focus outline on every control
- Every roof on the map is also in a table that works with the keyboard
- Colours on the map always come with a number in the table and in the details
- Every chart has a table with its numbers for screen readers
- Sliders announce their value with its unit

---

## Known Limitations

| Area | Limitation | Workaround |
|---|---|---|
| Map | Single roofs cannot be reached with the keyboard | The view "Roofs" lists the same roofs |
| Choosing an area | The position of the square is only visible on the map, not read out | Search for a place by name, type its coordinates, or move the map with the arrow keys |
| [API Docs](https://solarsight.tanisheesh.in/api-docs) | Rendered by a third-party component that we do not test | The same content is JSON at [/api/openapi.json](https://solarsight.tanisheesh.in/api/openapi.json) |

---

## Reporting a Barrier

1. **GitHub issue:** [Open a bug report](../../issues/new?template=bug_report.yml) with the page, the browser and the assistive technology.
2. **Email:** [hi@tanisheesh.in](mailto:hi@tanisheesh.in) with the subject `Accessibility: SolarSight`.

We aim to answer within **5 business days**.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
