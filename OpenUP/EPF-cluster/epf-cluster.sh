. ../env.sh ../
$kubectl apply -f ubuntu-2404-container-disk.yaml
$kubectl wait dv ubuntu-2404-container-disk --for condition=Bound --timeout=4800s
export CLUSTER_TOPOLOGY=true
clusterctl init --infrastructure kubevirt --target-namespace default --wait-providers
export NODE_VM_IMAGE_TEMPLATE="quay.io/capk/ubuntu-2404-container-disk:v1.34.1"
export CAPK_GUEST_K8S_VERSION="${NODE_VM_IMAGE_TEMPLATE/*:/}"
export CRI_PATH="unix:///var/run/containerd/containerd.sock"
export STORAGE_CLASS_NAME="ceph-rbd"
export ROOT_VOLUME_SIZE="30Gi"
#rm epf-cluster.yaml
#clusterctl generate cluster epf-cluster --kubernetes-version ${CAPK_GUEST_K8S_VERSION} --flavor lb-kccm --control-plane-machine-count 1 --infrastructure kubevirt --target-namespace default > epf-cluster.yaml
clusterctl upgrade apply --contract v1beta2 --wait-providers
rm -r -d $SECRET_DIR
mkdir $SECRET_DIR
../registry.sh quay.io "kubevirt/kubevirt-cloud-controller-manager:v0.6.0"

$kubectl apply -f epf-cluster-v1beta2.yaml
$kubectl wait cluster epf-cluster --for condition=RemoteConnectionProbe --timeout=3600s

rm ${EPF_CLUSTER_KUBE_CONFIG}
clusterctl get kubeconfig epf-cluster > ${EPF_CLUSTER_KUBE_CONFIG}
../secret.sh epf-cluster

rm ${EPF_CLUSTER_SSH_KEY}
$kubectl get secret epf-cluster-ssh-keys -o jsonpath='{.data.key}' | base64 --decode > ${EPF_CLUSTER_SSH_KEY}
chmod 600 ${EPF_CLUSTER_SSH_KEY}

$kubectl wait cluster epf-cluster --for condition=Available --timeout=1200s

cd cilium
./cilium.sh
./gateway.sh
cd ../

VM_IP=$(kubectl get vmi --no-headers | awk '{print $4}')
#ssh -i ${EPF_CLUSTER_SSH_KEY} -o StrictHostKeyChecking=accept-new capk@${VM_IP} 'bash -s' < disk.sh

$kubectl wait cluster epf-cluster --for condition=ControlPlaneAvailable --timeout=3600s

CUR_KUBECONFIG=$KUBECONFIG
export KUBECONFIG=$EPF_CLUSTER_KUBE_CONFIG

cd CSI-Snapshotter
./csi-snapshotter.sh
cd ../

export KUBECONFIG=$CUR_KUBECONFIG

cd Rook-Ceph
./rook-ceph.sh
cd ../

$kubectl --kubeconfig=${EPF_CLUSTER_KUBE_CONFIG} annotate namespace default clustermesh.cilium.io/global="true"
$kubectl --kubeconfig=${EPF_CLUSTER_KUBE_CONFIG} create namespace $STAGING_NAMESPACE
$kubectl --kubeconfig=${EPF_CLUSTER_KUBE_CONFIG} create namespace $PRODUCTION_NAMESPACE
