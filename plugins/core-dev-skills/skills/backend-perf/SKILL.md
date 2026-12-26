---
name: backend-perf
description: >-
  Use when designing, reviewing, or optimizing backend APIs, database queries,
  caching, background jobs, or scalability bottlenecks (N+1 queries, pagination,
  connection pooling, timeouts, rate limiting, latency p95/p99).
---

# Rendimiento y Arquitectura Backend (`backend-perf`)

Checklist accionable para diseñar, auditar y optimizar servicios backend, acceso a datos y APIs sin caer en optimización prematura.

## Gate 0 — Mide antes de tocar
- **Prioriza por impacto acumulado** ($\text{latencia} \times \text{frecuencia}$), mirando percentiles altos (**p95 / p99**) y nunca solo promedios.
- Identifica qué recurso se satura primero (**CPU, RAM, pool de conexiones, I/O de disco o red**) antes de cambiar código o añadir caché.
- Si no hay evidencia ni riesgo estructural evidente, no añadas complejidad especulativa.

## 1. Acceso a datos y SQL
- **Índices y compromisos:** alinea índices con los patrones reales de `WHERE`/`JOIN`/`ORDER BY` (asumiendo su coste en escrituras y RAM).
- **Proyección mínima:** selecciona solo las columnas necesarias (`SELECT col1, col2`, nunca `SELECT *` en rutas calientes).
- **Cero consultas en bucle ($N+1$):** usa `JOIN`, `IN (...)` por lotes o carga ansiosa controlada (`EntityGraph`/DataLoader) en lugar de disparar queries dentro de bucles.

## 2. Conexiones y paginación
- **Connection pooling:** reutiliza conexiones a BD y clientes HTTP; dimensiona el pool respecto al número real de workers/núcleos.
- **Paginación por cursor (*keyset pagination*):** en colecciones grandes o con desplazamiento profundo, sustituye `OFFSET` por comparación indexada (`WHERE (created_at, id) < (?, ?)`).

## 3. Caché y protección contra estampidas
- **Cachea trabajo costoso y compartido** con clave determinista y estrategia de invalidación explícita.
- **Evita *cache stampede*:** aplica *single-flight* (bloqueo por clave), *stale-while-revalidate* y **TTL con variación aleatoria (*jitter*)** para impedir expiraciones masivas simultáneas.

## 4. Red, payloads y capa de borde (Edge / CDN)
- **Minimiza el peso en red:** habilita compresión (`gzip`/`br`), devuelve solo campos consumidos por el cliente y evita serialización innecesaria.
- **Descarga en el borde:** usa cabeceras HTTP estándar (`Cache-Control`, `ETag`) en estáticos y respuestas compartidas, declarando explícitamente qué respuestas dinámicas son cacheables.
- **Metadatos mínimos por petición:** mantén cookies, JWT y cabeceras personalizadas estrictamente acotados (solo identificadores esenciales; evita errores `431`/`413` en proxies).

## 5. Trabajo asíncrono y desacoplamiento
- Saca del flujo síncrono HTTP cualquier operación lenta o externa (emails, generación de PDFs/exportaciones, webhooks, integraciones de terceros).
- Ejecuta en colas/workers con **reintentos con *backoff* exponencial + *jitter*** y **operaciones idempotentes** (claves de idempotencia o constraints únicos).

## 6. Resiliencia frente a saturación y fallos en cascada
- **Timeouts estrictos** en toda llamada externa (conexión y lectura; nunca esperas infinitas).
- **Protección de entrada y salida:** combina *rate limiting*, *circuit breakers* y degradación controlada (*feature flags* / respuestas parciales seguras).

## Formato de revisión
Para cada hallazgo reporta: `archivo:línea`, cuello de botella concreto, compromiso/coste del cambio y verificación medible (`EXPLAIN ANALYZE`, benchmark local o test de carga/latencia).
