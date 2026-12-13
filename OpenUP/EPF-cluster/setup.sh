. ../env.sh ../

cd ../

cd KEDA
./keda.sh
cd ../

cd KubeElasti
./elasti.sh
cd ../

CUR_KUBECONFIG=$KUBECONFIG
export KUBECONFIG=$EPF_CLUSTER_KUBE_CONFIG

cd metrics-server
./metrics-server.sh
cd ../

export KUBECONFIG=$CUR_KUBECONFIG

cd Prometheus
./prometheus.sh
cd ../

cd Jaeger
./jaeger.sh
cd ../

cd WildFly
./wildfly.sh
cd ../

cd RustFS
./rustfs.sh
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

