. ../env.sh ../
$helm repo add kubeai https://www.kubeai.org
$helm repo update
#../registry.sh docker.io "vllm/vllm-openai:v0.31.0"
../secret.sh huggingface
$kubectl apply -f pvc.yaml
#$kubectl delete --wait -f job.yaml
$kubectl create -f job.yaml
IP=$($kubectl get svc -n kube-system --no-headers cilium-ingress | awk '{print $4}')
HOST=$(echo "$IP" | tr '.' '-')
HOST="llm-$HOST.nip.io"
$helm upgrade --install kubeai kubeai/kubeai --version "0.25.1" --wait -f values.yaml \
	--set "ingress.rules[0].host=$HOST"
$helm upgrade --install --reuse-values --wait kubeai-models kubeai/models --version "0.25.1" -f models/values.yaml
$kubectl apply -f service-export.yaml
#$kubectl exec -it model-gemma4-e4b-it-qat-5f7f748bf5-7c246 -- ollama run gemma4-e4b-it-qat
#kubectl patch Model granite-4.1-3b-awq-int4 -p '{"metadata":{"finalizers":[]}}' --type=merge