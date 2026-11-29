. ../env.sh ../
tag="$1"
config="$2"
if [ -z "$config" ]; then
    kubectl_cmd="$kubectl"
else
    kubectl_cmd="$kubectl --kubeconfig=$config"
fi
$kubectl_cmd kustomize "https://github.com/kubernetes-csi/external-snapshotter/client/config/crd?ref=$tag" | $kubectl_cmd apply --server-side --force-conflicts -f -
$kubectl_cmd -n kube-system kustomize "https://github.com/kubernetes-csi/external-snapshotter/deploy/kubernetes/snapshot-controller?ref=$tag" | $kubectl_cmd apply --server-side --force-conflicts -f -
$kubectl_cmd kustomize "https://github.com/kubernetes-csi/external-snapshotter/deploy/kubernetes/csi-snapshotter" | $kubectl_cmd delete --wait -f -