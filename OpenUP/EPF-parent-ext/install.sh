. ../env.sh ../
../secret.sh redis-auth default "$EPF_CLUSTER_KUBE_CONFIG"
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG dependency update
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG dependency build
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG upgrade --install epf-parent ./ --wait --rollback-on-failure --debug --set "epf-parent.imagePullPolicy=Always"
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG upgrade --install epf-parent ./ --wait --rollback-on-failure --debug --set "epf-parent.imagePullPolicy=IfNotPresent"