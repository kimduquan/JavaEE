. ../../env.sh ../../
. ../env.sh
# https://hub.docker.com/r/fatedier/frpc/tags
HELM_VALUES="-f target/helm/kubernetes/frpc/values.yaml"
KUBE_CONFIG="${EPF_CLUSTER_KUBE_CONFIG}"
IMAGE="fatedier/frpc:v0.72.0"
../../registry.sh ghcr.io "$IMAGE"
if [ "$DEPLOYMENT" = "production" ]; then
:
else
    HELM_VALUES="$HELM_VALUES -f values-$DEPLOYMENT_POSTFIX.yaml"
fi
mvn clean package -U
envsubst < frps.yaml | $kubectl --kubeconfig="${KUBE_CONFIG}" --namespace $NAMESPACE delete --wait -f -
$kubectl --kubeconfig="${KUBE_CONFIG}" --namespace $NAMESPACE delete configmap frpc --wait
$kubectl --kubeconfig="${KUBE_CONFIG}" --namespace $NAMESPACE create configmap frpc --from-file=frpc=frpc.toml
envsubst < frps.yaml | $kubectl --kubeconfig="${KUBE_CONFIG}" --namespace $NAMESPACE apply -f -
$kubectl --kubeconfig="${KUBE_CONFIG}" --namespace $NAMESPACE wait --for=jsonpath='{.endpoints[*].conditions.ready}'='true' endpointslice -l kubernetes.io/service-name=frps
$kubectl --kubeconfig="${KUBE_CONFIG}" --namespace $NAMESPACE delete --wait hpa frpc
$helm --kubeconfig="${KUBE_CONFIG}" --namespace $NAMESPACE uninstall --wait frpc
$helm --kubeconfig="${KUBE_CONFIG}" --namespace $NAMESPACE upgrade --install frpc target/helm/kubernetes/frpc --wait $HELM_VALUES \
	--set "app.image=$EPF_CLUSTER_IMAGE_REGISTRY/$IMAGE" #\
#	--set "app.envs.FRP_SERVER_ADDR=$GATEWAY_IP"
$kubectl --kubeconfig="${KUBE_CONFIG}" --namespace $NAMESPACE autoscale deployment frpc --max 1