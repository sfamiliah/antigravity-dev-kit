---
name: web-launch-audit
description: >-
  Pre-launch web audit for Spain/EU production releases. Orchestrates security-review,
  deterministic SEO/HTML/placeholder checks, E2E verification, and LSSI-CE/RGPD/AEPD cookie compliance.
---

# Auditoría Pre-Lanzamiento Web (España / UE)

Ejecuta verificaciones **reales y deterministas** antes de publicar una web en producción. No aprobar ningún punto solo por opinión del modelo.

## Gate 0 — Seguridad (obligatorio, delegar)
- Activa y completa `security-review` (`gitleaks`, `osv-scanner --offline`, `ruff` y checklist OWASP).
- En entorno staging/producción (con permiso de red), verificar HTTPS y redirección HTTP->HTTPS + cabeceras (`Strict-Transport-Security`, `Content-Security-Policy`, `X-Content-Type-Options`, `Referrer-Policy`) con `curl -sI`.

## Gate 1 — Comprobación estática determinista (offline en sandbox)
Ejecuta [scripts/prelaunch_check.py](./scripts/prelaunch_check.py) sobre el directorio de build (`dist/`, `out/`, `.next/`, `public/`):
```bash
python3 <ruta_a_esta_skill>/scripts/prelaunch_check.py <ruta_build>
```
Corrige cada hallazgo: `<title>` único (sin `Vite App`/`Home`/`Document`), `meta description`, etiquetas Open Graph (`og:*`), `<link rel="icon">`, `sitemap.xml`, atributos `alt` en `<img>`, enlaces vacíos/`href="#"` y placeholders (`lorem ipsum`, `example.com`, teléfonos ficticios, `TODO`).

## Gate 2 — QA, rendimiento y E2E (runtime real)
- **Formularios y 404:** Usar `webapp-testing` (Playwright headless) o el subagente `browser` para comprobar envío real de formularios (estados de carga/error/éxito), página 404 personalizada y ausencia de enlaces rotos (4xx/5xx) y errores de consola.
- **Imágenes y rendimiento:** Comprobar formatos modernos (`webp`/`avif`), pesos anómalos (>300 KB en hero) y ejecutar Lighthouse si está disponible en el proyecto/CI (Core Web Vitals: LCP, CLS, INP).
- **Responsividad y cross-browser:** Verificar viewports móvil (375px), tablet (768px) y escritorio (1440px); si el proyecto usa `@playwright/test`, lanzar matriz Chromium/Firefox/WebKit.
- **Analítica:** Verificar que solo dispara eventos **tras** consentimiento (salvo solución *cookieless* exenta).

## Gate 3 — Cumplimiento Legal (España / UE)
- **Aviso Legal (Art. 10 LSSI-CE):** Accesible desde footer con nombre/razón social, NIF/CIF, domicilio, email de contacto y datos registrales (si aplica).
- **Política de Privacidad (RGPD / LOPDGDD):** Responsable, finalidad, base jurídica, plazos de conservación, destinatarios/transferencias, derechos ARSULIPO y reclamación ante la AEPD; checkboxes de consentimiento sin premarcar en formularios.
- **Cookies (Guía AEPD):** Comprobar **en navegador real** que: (1) no se instalan cookies analíticas/marketing ni peticiones a trackers antes del consentimiento; (2) la 1ª capa incluye botón **Rechazar** al mismo nivel visual que **Aceptar** (sin patrones engañosos) y enlace a configuración/2ª capa; (3) existe mecanismo permanente para revocar consentimiento; (4) seguir navegando no consiente.
- **Condiciones / Accesibilidad:** Términos y condiciones si hay servicio/venta (derecho de desistimiento 14 días en e-commerce UE) y revisión WCAG 2.1 AA (contraste, teclado, labels) si aplica Ley 11/2023 (EAA).

## Gate 4 — Contenido, UX y Conversión (aplicar solo si corresponde al producto)
- Revisar textos clave con `stop-slop` (sin relleno ni promesas genéricas).
- **Onboarding y conversión (productos *self-serve*):** entregar valor antes de pedir registro (demo/invitado/datos de ejemplo), pedir el registro en el punto de compromiso (guardar/exportar/compartir) y minimizar la fricción (OAuth/magic link sin formularios largos). *(Si la app maneja datos sensibles o identidad verificada obligatoria desde el segundo cero, marcar el registro diferido como `N/A` y centrar el foco en mínima fricción y CTAs claros.)*
- Verificar datos reales de contacto, página «Sobre nosotros» y enlaces a redes sociales reales.
- **Opcionales según tipo de producto** (marcar `N/A` si no aplica, no añadir ruido artificial): FAQs, chat/soporte, comparativa, newsletter, vídeo, botón compartir, barra de progreso/botón volver, changelog, sellos de pago.

## Formato del informe
Agrupar resultados en **Bloqueante (No publicar) / Mejorable / N/A**, indicando para cada punto el **comando o evidencia real ejecutada** y el estado de cada Gate (0–4).
