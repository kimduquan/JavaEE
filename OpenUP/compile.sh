. env.sh ./
mvn clean install -U -DskipTests -Dmaven.test.skip=true -Dnet.bytebuddy.experimental=true "-Dquarkus.container-image.registry=$EPF_CLUSTER_IMAGE_REGISTRY" -T 1C