. ../env.sh ../
../secret.sh redis-auth default "$EPF_CLUSTER_KUBE_CONFIG"
../secret.sh stripe
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG dependency update
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG dependency build
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG upgrade --install epf-parent ./ --wait --timeout 10m --rollback-on-failure --debug -f values.yaml \
	--set "parent.imagePullPolicy=Always"
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG upgrade --install epf-parent ./ --wait --timeout 10m --rollback-on-failure -f values.yaml