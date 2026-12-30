. ../env.sh ../

cd ../

cd KEDA
./keda.sh
cd ../

cd KubeElasti
./elasti.sh
cd ../

cd metrics-server
./metrics-server.sh "$EPF_CLUSTER_KUBE_CONFIG"
cd ../

cd Prometheus
./prometheus.sh
cd ../

cd Jaeger
./jaeger.sh
cd ../

cd WildFly
#./wildfly.sh
cd ../

cd RustFS
#./rustfs.sh
cd ../

