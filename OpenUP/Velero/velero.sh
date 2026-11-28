. ../env.sh ../
../registry.sh docker.io "velero/velero:v1.18.2"
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG repo add vmware-tanzu https://vmware-tanzu.github.io/helm-charts/
$helm --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG upgrade --install velero vmware-tanzu/velero --version 12.2.5 --wait -f values-velero.yaml \
	--set "image.repository=$EPF_CLUSTER_IMAGE_REGISTRY/velero/velero"