. ../env.sh ../
kube_config="$1"
if [ -z "$kube_config" ]; then
helm_cmd="$helm"
else
helm_cmd="$helm --kubeconfig=$kube_config"
fi
$helm_cmd repo add metrics-server https://kubernetes-sigs.github.io/metrics-server/ --force-update
$helm_cmd upgrade --install metrics-server metrics-server/metrics-server --version 3.14.0 -f values-metrics-server.yaml --wait --timeout 20m