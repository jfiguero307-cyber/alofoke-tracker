# Despliegue en Google Cloud (24/7)

## Opción 1: Google Cloud Compute Engine (`e2-micro` Always Free, recomendado para 24/7)
1. En [Google Cloud Console](https://console.cloud.google.com/compute/instances), crea una VM **`e2-micro`** (región `us-central1`, `us-west1` o `us-east1` para capa gratuita) con Ubuntu/Debian y marca **Permitir tráfico HTTP**.
2. Conéctate por SSH desde el navegador y ejecuta:
```bash
sudo apt-get update && sudo apt-get install -y docker.io
sudo systemctl enable --now docker
```
3. Sube los archivos `server.py` y `Dockerfile` a una carpeta `alofoke-tracker/` en la VM y ejecuta:
```bash
cd alofoke-tracker
sudo docker build -t alofoke-tracker .
sudo docker run -d --name alofoke-tracker --restart always -p 80:8080 -v $(pwd)/data:/app/data alofoke-tracker
```
4. Abre `http://IP_PUBLICA_DE_TU_VM` en cualquier navegador o teléfono. El contenedor queda encendido 24/7 y guarda el historial en `~/alofoke-tracker/data/superchats.jsonl`.

---

## Opción 2: Google Cloud Run (sin administrar servidor)
> Nota: Cloud Run escala a 0 si no hay tráfico; para que rastree 24/7 aunque nadie tenga abierta la página, activa `--min-instances=1` y `--no-cpu-throttling`.

```bash
gcloud run deploy alofoke-tracker \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --min-instances=1 \
  --no-cpu-throttling \
  --port=8080
```
