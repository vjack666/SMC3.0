# Fase 6 — Interfaz de análisis explicable (contrato M15 vigente)

## Orden de trabajo para los agentes

**Mandato.** Permite al usuario entender el recorrido de un evento desde la ruptura hasta su estado actual.

1. **Agente de presentación.** Organiza la ficha de arriba abajo: ruptura, zona, retest M15 y estado/invalidez M15. Para cada etapa muestra estado, hora cuando exista y motivo en español. Conserva la navegación y la selección de activo.
2. **Agente de calidad.** Prueba evento sin zona, zona sin retest, retest M15, POI invalidado y evidencia ausente. Verifica cambio de activo durante una carga, vista estrecha y navegación por teclado.
3. **Entregable de Hermes.** Mapa campo → texto visible y recorrido verificado. Aceptación: la ficha deja claro qué falta y a qué activo pertenece. El SSE de mensajería corresponde al puente de Hermes. Para el panel ICT conserva su mecanismo de actualización existente y evita añadir consultas periódicas.

## Objetivo
Mostrar qué evidencia M15 cerrada existe, qué falta y por qué el motor espera.

## Trabajo
- Renderizar estado, hora y motivo de transición.
- Separar contexto HTF, ruptura, POI, retest M15 e invalidez.
- Mostrar esperas y errores sin inventar datos.
- Distinguir hechos observados de hipótesis sin presentar stops, objetivos ni simulaciones activos.
- Conservar el mecanismo de actualización del panel. El SSE del puente de mensajería se mantiene separado.

## Delegación y aceptación
Delegar contrato UI, estados vacíos y accesibilidad/regresión visual. La interfaz debe ser explicable y nunca presentar una zona candidata como entrada confirmada.
