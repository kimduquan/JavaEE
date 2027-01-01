# https://raw.githubusercontent.com/searxng/searxng/master/container/docker-compose.yml
# https://raw.githubusercontent.com/searxng/searxng/master/container/.env.example
# https://github.com/searxng/searxng/blob/master/searx/settings.yml
. ../env.sh ../
cp settings.yml src/main/jib/etc/searxng/
mvn clean package -U
SEARXNG_IMAGE="searxng/searxng:latest"
../secret.sh searxng
../registry.sh docker.io "$SEARXNG_IMAGE"
REDIS_PASSWORD=$($kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG get secret redis-auth -o jsonpath='{.data.password}' | base64 --decode)
REDIS_URL="redis://:${REDIS_PASSWORD}@redis-master.default.svc.clusterset.local:6379/0"
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG upgrade --install searxng target/helm/kubernetes/searxng --wait --timeout 40m \
	--set "app.image=$EPF_CLUSTER_IMAGE_REGISTRY/$SEARXNG_IMAGE" \
	--set "app.envs.SEARXNG_VALKEY_URL=$REDIS_URL"