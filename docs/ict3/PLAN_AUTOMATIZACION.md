# Plan de automatización: agente de seguimiento ICT

**Estado:** propuesta; no implementada ni desplegada.

## Objetivo

Diseñar un agente que trabaje junto a SMC 3.0 y supervise continuamente los
instrumentos y eventos que requieran seguimiento. Debe conservar el contexto de
cada escenario y explicar qué ocurrió, qué falta y qué se está esperando.

El agente observa y comunica: no abre, modifica ni cierra operaciones. El
perfil de mercado es D1/H4/H1/M15; M5 y M1 no participan. Se mantiene la
política `OBSERVE_ONLY_NO_ORDER` y `entry_authorized=false`.

## Comportamiento esperado

1. Descubrir instrumentos y escenarios a partir de la información disponible,
   sin usar una watchlist predefinida como filtro previo.
2. Vigilar cada nueva vela cerrada de las temporalidades permitidas y actualizar
   los escenarios afectados. La vela en formación puede mostrarse como precio
   indicativo, pero no confirmar un evento.
3. Registrar hechos verificables, como ruptura, barrido de liquidez, formación
   o contacto de una zona, pérdida de aceptación e invalidación. Distinguir
   siempre un contacto de un rechazo o una confirmación.
4. Mantener por instrumento un expediente con contexto D1/H4/H1/M15, nivel o
   zona, dirección, evento, hora, evidencia, estado y motivo de espera. Por
   ejemplo: «ruptura observada; esperando un retroceso a la zona», únicamente
   cuando las evidencias del sistema permitan afirmarlo.
5. Priorizar la revisión mostrando la distancia porcentual del precio al borde
   más cercano de cada zona; dentro de la zona la distancia es cero. Ordenar por
   cercanía sin descartar automáticamente los demás candidatos por un único
   umbral fijo.
6. Mostrar el estocástico como contexto opcional, calculado con velas cerradas.
   `14,3,3` es un punto de partida habitual, no un ajuste validado. Ni los
   niveles `20/80` ni un cruce son filtros obligatorios o señales de entrada.
7. Incorporar las noticias que entregue el sistema con su fuente, instrumento
   o moneda relacionada, hora del evento, hora de recepción y estado disponible.
   Distinguir datos confirmados, previsiones, actualizaciones y noticias
   ausentes; no inventar calendarios, resultados ni efectos en el precio.
8. Informar los cambios relevantes y las esperas, con evidencia y hora. Evitar
   repetir un aviso por cada actualización de un mismo evento.

## Continuidad y recuperación

El objetivo es una supervisión disponible 24 horas, sujeta a que el equipo,
la alimentación, Windows, la conexión y las fuentes estén disponibles. No se
puede garantizar continuidad absoluta ni recuperación de velas que la fuente
no provea.

- Persistir el contexto, los eventos y los últimos cierres procesados por
  instrumento y temporalidad; no depender solo de la memoria del proceso.
- Al reiniciar o reconectar, recuperar el último estado y procesar las velas
  cerradas faltantes en orden temporal, sin duplicar transiciones ni avisos.
- Si existen huecos o datos no verificables, marcar el escenario como
  incompleto o desactualizado y conservar la última evidencia válida. No
  atribuir al agente eventos que no pudo observar o reconstruir.
- Reutilizar e integrar el supervisor, las guardas de cuenta DEMO y los
  mecanismos de recuperación del sistema. Añadir salud, latido, antigüedad del
  dato, motivo de indisponibilidad y alarmas por interrupción.
- Diseñar almacenamiento y copias de seguridad verificables para el contexto y
  los puntos de recuperación, sin incluir credenciales en registros.
- El descanso semanal actual sigue vigente. La supervisión continua durante
  ese descanso requiere definir cómo convivir con la parada programada y
  validarlo antes de cambiarla. Con mercado cerrado o sin feed, el agente debe
  informar el estado y no presentar precios anteriores como actuales.

## Integración con el plan maestro

- **Módulo 1:** supervisión, recuperación y coordinación con el ciclo semanal.
- **Módulo 3:** descubrimiento, estados causales, radar, expediente por
  instrumento e interfaz con cuatro gráficos genuinos por instrumento.
- **Módulo 4:** calidad, cobertura y trazabilidad de datos históricos.
- **Módulo 5:** replay causal y evaluación fuera de muestra de la priorización.
- **Módulo 6:** pruebas integradas, aceptación operativa y release con rollback.
- **Módulo 7:** adaptación a fuentes aprobadas, cambios de entorno y datos
  faltantes conforme a la política vigente.

La fuente de noticias, la definición exacta de eventos y su cobertura deben
verificarse en el sistema existente antes de comprometer su disponibilidad.
El diseño y la implementación no deben asumir que el candidato M3 aislado ya
está integrado o funcionando en producción.

## Verificación y aceptación

1. Probar, con datos simulados, una secuencia de ruptura, espera, contacto,
   invalidación y noticia asociada, comprobando hora y procedencia de cada
   hecho.
2. Reiniciar y reconectar entre velas; verificar recuperación ordenada,
   idempotencia, avisos sin duplicados y continuidad del contexto.
3. Probar datos atrasados, huecos, mercado cerrado, desconexión, revisión de
   noticias y falta de cobertura; mostrar el límite sin inventar información.
4. Comprobar invariancia causal por prefijos, D1/H4/H1/M15, ausencia de
   lecturas M1/M5 y ausencia de órdenes o acciones de cuenta.
5. Validar contrato HTTP, interfaz, accesibilidad y supervisión. Distinguir
   resultados de pruebas simuladas, integración y observación real.
6. Evaluar la priorización y el contexto estocástico fuera de muestra antes de
   atribuirles valor predictivo o mejoras de rendimiento.

No se ha programado una automatización, levantado un servicio ni certificado
operación permanente como parte de este plan.
