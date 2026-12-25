. ../env.sh ../
mvn clean package -U
MCP_SEARXNG_IMAGE="isokoliuk/mcp-searxng:latest"
../registry.sh docker.io "$MCP_SEARXNG_IMAGE"
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG upgrade --install mcp-searxng target/helm/kubernetes/mcp-searxng --wait --timeout 40m \
	--set "app.image=$EPF_CLUSTER_IMAGE_REGISTRY/$MCP_SEARXNG_IMAGE"