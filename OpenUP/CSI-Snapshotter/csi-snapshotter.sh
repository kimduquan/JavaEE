. ../env.sh ../
config="$1"
if [ -z "$config" ]; then
    kubectl_cmd="$kubectl"
else
    kubectl_cmd="$kubectl --kubeconfig=$config"
fi
$kubectl_cmd kustomize https://github.com/kubernetes-csi/external-snapshotter/client/config/crd | $kubectl_cmd create -f -
$kubectl_cmd -n kube-system kustomize https://github.com/kubernetes-csi/external-snapshotter/deploy/kubernetes/snapshot-controller | $kubectl_cmd create -f -
$kubectl_cmd kustomize https://github.com/kubernetes-csi/external-snapshotter/deploy/kubernetes/csi-snapshotter | $kubectl_cmd create -f -