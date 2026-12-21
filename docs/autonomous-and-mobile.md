# Modo Autónomo y Control desde el Móvil (Antigravity)

Guía práctica para ejecutar sesiones largas o autónomas con **Antigravity Dev Kit** y supervisarlas desde el móvil de forma segura, usando las capacidades nativas de **Google Antigravity** (sin bots externos ni proxies de credenciales).

---

## 1. Conectar tu PC con el móvil (Remote Control)

Antigravity incluye **Remote Control** nativo con conexión cifrada (WebRTC/WebSocket) para controlar tus sesiones locales desde el móvil mientras los builds y tests siguen corriendo en tu máquina.

### Paso 1 — Activar Remote Control en el escritorio
1. Abre **Google Antigravity Desktop** en tu ordenador (Linux, macOS o Windows).
2. Abre **Settings** (`Ctrl + ,` en Linux/Windows o `Cmd + ,` en macOS, o desde la esquina inferior izquierda).
3. Entra en **Application**.
4. Activa **Enable Remote Control**.
5. *(Opcional)* Pon un **Device Name** reconocible (ej. `pc-principal`).

### Paso 2 — Emparejar el móvil
Tienes dos opciones oficiales (ambas con tu **misma cuenta de Google**):

- **Opción A — App móvil nativa (Android / iOS):**
  1. Instala **Google Antigravity** desde Google Play o App Store e inicia sesión con la misma cuenta.
  2. Escanea con la app el **código QR** mostrado en *Settings > Application > Remote Control* de tu ordenador.
- **Opción B — Navegador móvil:**
  1. Abre [https://antigravity.google.com](https://antigravity.google.com) en Chrome o Safari e inicia sesión.
  2. Selecciona tu equipo en el selector de instancias.
  3. Añade la página a la pantalla de inicio (*Add to Home Screen*) para recibir **notificaciones push**.

> **Seguridad:** trata el código QR y los enlaces de emparejamiento como una contraseña; nunca los compartas ni los muestres en capturas.

*(Si además quieres lanzar tareas sin dejar tu ordenador encendido, en el mismo selector del móvil puedes usar **Remote Agents** en entornos cloud aislados gestionados por Google.)*

---

## 2. Cómo lanzar una sesión autónoma segura

Combina 4 piezas ya integradas en tu entorno:

1. **Aislamiento en rama/worktree:** pide al agente usar `dev-flow` (*"modo desarrollo: <objetivo>"*) para aislar el trabajo en una rama nueva o `git worktree` (nunca directo sobre `main`).
2. **Motor autónomo nativo:** usa el comando **`/goal`** en el chat (pensado para tareas largas o nocturnas: no se detiene hasta verificar el objetivo) junto con **`Orchestrator (Neon)`** o **`Gemini 4 Neon (Medium/High)`**.
3. **Gate de cierre opcional (`.agy-dev-mode`):** al activar `.agy-dev-mode` en la raíz del proyecto (ignorado en `.git/info/exclude`), el hook `Stop` (`dev-flow-gate.py`) impide que el agente cierre si quedan errores de sintaxis Python/JSON/Bash o de `ruff` en los archivos tocados (con límite de 1 continuación para evitar bucles).
4. **Supervisión por notificaciones push:**
   - Dentro del **Terminal Sandbox** (workspace confinado, sin red por defecto), el agente edita archivos y ejecuta tests/linters sin interrumpirte.
   - **`safety-gate.py`** sigue bloqueando destructivos y claves privadas (`deny`), y solo te manda una notificación al móvil (`force_ask`) cuando llega a una frontera real (`git push`, lectura de `.env`, limpieza de Docker o salir del sandbox para instalar un paquete).
   - Cuando el agente termina (o se bloquea tras 2 fallos seguidos), recibes un aviso push en el móvil para revisar el diff y aprobar con una mano.

### Plantilla de prompt para lanzar antes de irte
```text
/goal Usa dev-flow en modo autónomo sobre una nueva rama/worktree:
Objetivo: <describe la feature o bugfix con precisión>
Criterio de verificación: <ej. pytest -q y ruff check . en verde>
Reglas: crea .agy-dev-mode (en .git/info/exclude), detente y avísame si el mismo fallo se repite 2 veces, y no hagas git push sin mi aprobación.
```

---

## 3. Cómo funcionan los nuevos hooks del kit (y cómo desactivarlos)

| Hook | Evento | Coste en contexto | Comportamiento |
| :--- | :--- | :--- | :--- |
| **`global-model-advisor`** (`model-advisor.py`) | `PreInvocation` (`invocationNum == 0`) | **0 tokens al modelo** (`metadata.user_markdown`) | Muestra 1 línea discreta solo para ti cuando detecta desajuste claro entre `modelName` y la tarea (ej. `Hydrogen XHigh` legacy, arquitectura/seguridad en `Helium Low/Medium`, o resumen trivial en `Carbon`/`Neon High`). |
| **`global-dev-flow-gate`** (`dev-flow-gate.py`) | `Stop` (`NO_TOOL_CALL`, 1 vez máx.) | **0 tokens** si no existe `.agy-dev-mode` | Solo actúa en proyectos donde creas `.agy-dev-mode`; valida sintaxis/JSON/Bash/`ruff` en archivos modificados antes de dejar cerrar la tarea. |

Si en algún momento quieres desactivar uno de los dos sin tocar el resto, añade `"enabled": false` dentro de su entrada en `~/.gemini/config/plugins/core-guardrails/hooks.json`.
