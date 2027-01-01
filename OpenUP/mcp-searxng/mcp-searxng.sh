. ../env.sh ../
MCP_SEARXNG_IMAGE="isokoliuk/mcp-searxng:latest"
../registry.sh docker.io "$MCP_SEARXNG_IMAGE"
MCP_SEARCH_IP=$($kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG get svc -n kube-system --no-headers cilium-ingress | awk '{print $4}')
MCP_SEARCH_HOST=$(echo "$MCP_SEARCH_IP" | tr '.' '-')
MCP_SEARCH_HOST="search-$MCP_SEARCH_HOST.nip.io"
mvn clean package -U "-Dquarkus.kubernetes.ingress.host=$MCP_SEARCH_HOST"
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG upgrade --install mcp-searxng target/helm/kubernetes/mcp-searxng --wait --timeout 40m \
	--set "app.image=$EPF_CLUSTER_IMAGE_REGISTRY/$MCP_SEARXNG_IMAGE"