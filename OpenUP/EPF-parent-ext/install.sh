. ../env.sh ../
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG dependency build .
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG upgrade --install epf-parent epf-parent --wait --atomic --debug