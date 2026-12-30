. ../env.sh ../
cd ../

cd PostgreSQL
$kubectl --kubeconfig=${EPF_CLUSTER_KUBE_CONFIG} apply -f service-import.yaml
cd ../

cd Redis
$kubectl --kubeconfig=${EPF_CLUSTER_KUBE_CONFIG} apply -f service-import.yaml
../secret.sh redis-auth default "$EPF_CLUSTER_KUBE_CONFIG"
cd ../

cd Kafka
$kubectl --kubeconfig=${EPF_CLUSTER_KUBE_CONFIG} apply -f service-import.yaml
cd ../

cd KubeAI
$kubectl --kubeconfig=${EPF_CLUSTER_KUBE_CONFIG} apply -f service-import.yaml
cd ../
