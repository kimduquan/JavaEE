. ../env.sh ../
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG dependency build EPF-parent-ext
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG upgrade --install epf-parent EPF-parent-ext --wait --atomic --debug