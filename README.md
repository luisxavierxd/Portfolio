# Portfolio — Luis Xavier García Pimentel Ascencio

**ES** — Sitio personal de Luis Xavier García Pimentel Ascencio, estudiante de ingeniería en
robótica (Tec de Monterrey, Guadalajara). Presenta proyectos y funciona también como página de
reservación de citas (Calendly integrado). Sitio estático: HTML, CSS y JavaScript puro, sin
frameworks ni build step.

**EN** — Personal site for Luis Xavier García Pimentel Ascencio, robotics engineering student
(Tec de Monterrey, Guadalajara). Showcases projects and doubles as a booking page (embedded
Calendly). Static site: plain HTML, CSS, and vanilla JavaScript, no frameworks, no build step.

## Licencia / License

> **Licencia / License** — El código está bajo licencia **MIT** (ver `LICENSE`). El contenido del sitio (textos, descripciones y diseño) está bajo **CC BY 4.0** (ver `LICENSE-content`). · The code is licensed under **MIT** (see `LICENSE`); the site content (text, descriptions, and design) under **CC BY 4.0** (see `LICENSE-content`).

## Deploy

1. Public repo, e.g. `portfolio` (or reuse `luisxavierxd.github.io` to serve at root).
2. Create the repo on GitHub and add it as a remote (`git remote add origin <url>`). · Crea el repo en GitHub y agrégalo como remoto (`git remote add origin <url>`).
3. Push files to the default branch.
4. Settings → Pages → Deploy from a branch → `main` / root.
5. Live at `https://luisxavierxd.github.io/Portfolio/`. The `og:url` and `og:image` tags in **every page** are absolute and match the repository name, capital P included — **update them all if the site is ever served from a different path.** · Las etiquetas `og:url` y `og:image` de **cada página** son absolutas y coinciden con el nombre del repositorio, con P mayúscula; **actualízalas todas si el sitio pasa a servirse desde otra ruta.**
6. `.nojekyll` keeps GitHub from processing the static files.

## Pages

`index.html` is the landing board: one featured module per category, each linking to that
category's own page. Internal links are **extensionless** (`/robotica`, home is `/Portfolio/`) —
GitHub Pages serves each `X.html` file at `/X`, so the source files keep their `.html` names while
the URLs stay clean. · Los enlaces internos son **sin extensión** (`/robotica`, el inicio es
`/Portfolio/`): GitHub Pages sirve cada archivo `X.html` en `/X`, así que los archivos fuente
conservan su nombre `.html` mientras las URLs quedan limpias. Every page shares `styles.css` and `main.js` — there is no build step, so a
copy change goes in the `i18n` dictionary in `main.js` **and** in the matching inline Spanish
default in the HTML (the inline text is what a visitor without JavaScript sees).

| Page | Contents |
|---|---|
| `index.html` | Hero, 6 featured modules, narrative About, booking |
| `robotica.html` | Elyos Racing · control y autonomía (hero), JTCS, Robot Interprepas, OmniSim, AgroBot |
| `senales.html` | NeuroBeat, Malaria · Dielectroforesis |
| `telemetria.html` | Coche MadRams, Quantum Speed Racing |
| `coche-elyos.html`, `coche-madrams.html`, `quantum.html` | Vehicle pages, rendered from the `VEHICLES` table in `main.js`; Elyos and MadRams carry an orbitable 3D model (`assets/3d/`, self-hosted `<model-viewer>` + Draco) |
| `software.html` | TelemetryStack, Mapa TEC GDL, Loopzels, Frenado Magnético |
| `ia.html` | Banky, claude-unlimited, LaTeX Studio, websight, exploded-view, unreal-claude-engine, watermarks-remover |
| `formacion.html` | Cursos MadRams, Cuaderno del Borrego + the three-block training program |

## Local preview

```
python serve.py
```

Then open `http://localhost:8000/`. Use `serve.py` (not `python -m http.server`) so the local server resolves clean URLs the way GitHub Pages does — `/robotica` is served from `robotica.html` — and in-site navigation behaves exactly like production. · Usa `serve.py` (no `python -m http.server`) para que el servidor local resuelva las URLs limpias igual que GitHub Pages — `/robotica` se sirve desde `robotica.html` — y la navegación interna se comporte igual que en producción.

Serving over HTTP is required — opening `index.html` directly from disk (`file://`) will not work, because the page's own Content-Security-Policy blocks that origin. · Es necesario servir por HTTP — abrir `index.html` directamente desde el disco (`file://`) no funciona, porque la Content-Security-Policy de la página bloquea ese origen.

The language can be deep-linked with `?lang=es` / `?lang=en` (e.g. `http://localhost:8000/telemetria?lang=en`), and it follows the visitor across pages. The older `#es` / `#en` links still work and are upgraded to the query form on arrival. · El idioma se puede enlazar con `?lang=es` / `?lang=en` (p. ej. `http://localhost:8000/telemetria.html?lang=en`) y viaja con el visitante entre páginas. Los enlaces antiguos `#es` / `#en` siguen funcionando y se convierten al nuevo formato al entrar.
