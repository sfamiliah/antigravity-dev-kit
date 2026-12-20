# Contribuir

Las contribuciones son bienvenidas siempre que respeten la filosofía mínima y segura del entorno:

1. **Simplicidad primero:** no añadas plugins, skills ni MCPs que solapen con capacidades ya cubiertas o que disparen el coste de contexto en reposo.
2. **Referenciar, no copiar:** no incluyas código fuente de terceros dentro del repositorio; añádelo a [dependencies.lock.json](dependencies.lock.json) y [DEPENDENCIES.md](DEPENDENCIES.md) con licencia compatible (MIT / Apache-2.0), commit fijado y justificación.
3. **Portabilidad y limpieza:** sin rutas absolutas, nombres de usuario, correos ni datos personales. Todos los scripts Python deben usar solo biblioteca estándar (`stdlib`) y pasar `ruff check`.
4. **Verificación obligatoria antes de abrir PR:**
   - `gitleaks dir . --no-banner --redact` sin hallazgos.
   - `python3 scripts/install.py --target-dir /tmp/agy-pr-test --yes` + validación `agy plugin validate --strict` en cada plugin instalado.
   - Prueba de idempotencia (ejecutar dos veces) y desinstalación (`--uninstall --yes`).
