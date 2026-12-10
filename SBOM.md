# SBOM — Lista de componentes del paquete (Proyecto 5, sección 5)

El SBOM completo y legible por máquina está en `sbom.json` (formato CycloneDX 1.6).
Este archivo es el resumen legible por personas.

## Componentes

| Componente | Versión | Origen | Licencia | Uso |
|---|---|---|---|---|
| openvino-genai | 2026.5.0.0 | PyPI | Apache 2.0 | Runtime de inferencia (LLMPipeline) |
| openvino | 2026.5.0 | PyPI | Apache 2.0 | Motor de inferencia |
| openvino-tokenizers | 2026.5.0.0 | PyPI | Apache 2.0 | Tokenizer/detokenizer OpenVINO |
| psutil | 7.2.2 | PyPI | BSD 3-Clause | Medición de CPU y memoria en la demo |
| huggingface-hub | 2.6.0 | PyPI | Apache 2.0 | Descarga del modelo (solo instalación) |
| Qwen2.5-3B-Instruct INT4 (OV) | EmbeddedLLM/Qwen2.5-3B-Instruct-int4-sym-ov | Hugging Face | Apache 2.0 | Modelo local (~1,78 GB, 3 090 M parámetros) |

## Notas

- El modelo **no** se incluye en el paquete: se descarga con el comando del
  README. El SBOM lo registra con su URL y su tamaño para verificarlo.
- No hay dependencias de servicios en la nube en tiempo de ejecución.
- Generado el 2026-12-08 a partir de `requirements.txt` (versiones fijas con `==`)
  y de los metadatos del modelo descargado.

## Verificación del paquete

```powershell
# Hash del ZIP del repositorio (se calcula al empaquetar; ver el reporte)
certutil -hashfile nexops-5-local-repo.zip SHA256
```
