. ../env.sh ../
../secret.sh nextauth
../secret.sh copilotkit
../secret.sh stripe
$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG create configmap stripe --from-literal=PRODUCT_ID=""
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG dependency build EPF-parent-ext
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG upgrade --install epf-parent EPF-parent-ext --wait --atomic --debug