. ../env.sh ../
sudo snap info k8s
sudo snap refresh k8s
sudo snap install k8s --classic --channel=1.36-classic/candidate
sudo k8s bootstrap --file bootstrap-config.yaml --timeout 5m
sudo k8s status --wait-ready --timeout 5m
NODENAME=$(cat /etc/hostname)
sudo k8s kubectl label node $NODENAME nvidia.com/gpu.present=true
sudo k8s kubectl annotate namespace default clustermesh.cilium.io/global="true"
sudo snap install kubectl --classic
sudo k8s config > ~/.kube/config
sudo snap install helm --classic

sudo mkdir -p "/etc/containerd/hosts.d/$EPF_CLUSTER_IMAGE_REGISTRY"
sudo cp ../hosts.toml "/etc/containerd/hosts.d/$EPF_CLUSTER_IMAGE_REGISTRY"
sudo snap restart k8s.containerd

./cilium.sh