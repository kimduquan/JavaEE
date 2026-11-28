. ../env.sh ../
$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f volume-snapshot-content.yaml
$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f volume-snapshot.yaml
$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG wait volumesnapshot/gitea-shared-storage --for=jsonpath='{.status.readyToUse}'=true
$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f gitea-shared-storage.yaml