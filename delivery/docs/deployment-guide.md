# Deployment Guide

## Helm Install

```bash
helm install financial-rag delivery/helm/financial-rag \
  --set secrets.openaiApiKey=*** \
  --set secrets.cohereApiKey=*** \
  --set secrets.jwtPrivateKey="$(cat jwt_private.pem)" \
  --set secrets.jwtPublicKey="$(cat jwt_public.pem)" \
  --set secrets.adminPassword=***
```

## Upgrade

```bash
helm upgrade financial-rag delivery/helm/financial-rag -f delivery/helm/financial-rag/values-prod.yaml
```
