SECRET="$1"
SECRET_NAMESPACE="$2"
KUBE_CONFIG="$3"
if [ -z "$SECRET" ]; then
	:
else
	if [ -z "$SECRET_NAMESPACE" ]; then
		SECRET_FILE="$SECRET_DIR/$SECRET.yaml"
	else
		mkdir "$SECRET_DIR/$SECRET_NAMESPACE"
		SECRET_FILE="$SECRET_DIR/$SECRET_NAMESPACE/$SECRET.yaml"
	fi
	export DEFAULT_PASSWORD=
	if [ -f "$SECRET_FILE" ]; then
		:
	elif [ "$SECRET" = "epf-cluster" ]; then
		$kubectl create secret generic $SECRET \
			--from-file=value=${EPF_CLUSTER_KUBE_CONFIG} \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "keycloak-admin" ]; then
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG create secret generic $SECRET \
			--from-literal=CLIENT_SECRET='y1wf2SyO6p8eZq65KbvbNB1gE0cEYyMx' \
			--from-literal=CLIENT_ID='admin-cli' \
			--from-literal=PASSWORD=${DEFAULT_PASSWORD} \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "keycloak-db" ]; then
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG create secret generic $SECRET \
			--from-literal=DATABASE_USER='keycloak.keycloak' \
			--from-literal=DATABASE_PASSWORD=${DEFAULT_PASSWORD} \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "postgresql" ]; then
		$kubectl create secret generic $SECRET \
			--from-literal=postgres-password=${DEFAULT_PASSWORD} \
			--from-literal=password=${DEFAULT_PASSWORD} \
			--from-literal=replication-password=${DEFAULT_PASSWORD} \
			--from-literal=initdb-password=${DEFAULT_PASSWORD} \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl apply -f "$SECRET_FILE"
	elif echo "$SECRET" | grep -q "\."; then
		envsubst < "$SECRET" > "$SECRET.tmp"
		mv "$SECRET.tmp" "$SECRET"
	elif [ "$SECRET" = "supavisor" ]; then
		
		#kubectl create secret generic supavisor --from-literal=SECRET_KEY_BASE="$(openssl rand -hex 32)" --from-literal=API_JWT_SECRET="$(openssl rand -hex 32)" --from-literal=METRICS_JWT_SECRET="$(openssl rand -hex 32)" --from-literal=VAULT_ENC_KEY="$(openssl rand -hex 16)"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG create secret generic $SECRET \
			--from-literal=SECRET_KEY_BASE="dc9b087847b1028cd666cc99b7d1755cbda89558d6c8c349202dab51a01d00bb" \
			--from-literal=API_JWT_SECRET="983cbf9422aba2dd9239e076497f5aaf9ee5acd8a5d939dc3b82ba661ea130d9" \
			--from-literal=METRICS_JWT_SECRET="1e8ab580d84b238266233ce08d0846aafcfd7ae2fc140472b8014f296b5384e0" \
			--from-literal=VAULT_ENC_KEY="3b1f4dad7cc7f6151359b1072152650f" \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "oidc" ]; then
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG create secret generic $SECRET \
			--from-literal=OIDC_CLIENT_SECRET='cIkzKJZ4A7jXKpXfaxC4GaLxJAmmEqhP' \
			--from-literal=OIDC_CLIENT_ID='account'\
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "huggingface" ]; then
		$kubectl create secret generic $SECRET \
			--from-literal=token='' \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "gitea-secret" ]; then
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG create secret generic $SECRET -n $SECRET_NAMESPACE \
			--from-literal=database_user='gitea.gitea' \
			--from-literal=database_passwd=${DEFAULT_PASSWORD} \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "gitea-admin-secret" ]; then
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG create secret generic $SECRET -n $SECRET_NAMESPACE \
			--from-literal=email='' \
			--from-literal=username='gitea_admin' \
			--from-literal=password=${DEFAULT_PASSWORD} \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "gitea-oauth-secret" ]; then
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG create secret generic $SECRET -n $SECRET_NAMESPACE \
			--from-literal=secret='cIkzKJZ4A7jXKpXfaxC4GaLxJAmmEqhP' \
			--from-literal=key='account' \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "smtp" ]; then
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG create secret generic $SECRET \
			--from-literal=host='' \
			--from-literal=user='' \
			--from-literal=password='' \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "gitea-smtp" ]; then
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG create secret generic $SECRET -n $SECRET_NAMESPACE \
			--from-literal=host='' \
			--from-literal=user='' \
			--from-literal=password='' \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "redis-auth" ]; then
		$kubectl create secret generic $SECRET \
			--from-literal=password=${DEFAULT_PASSWORD} \
			--dry-run=client -o yaml > "$SECRET_FILE"
		if [ -z "$KUBE_CONFIG" ]; then
			$kubectl apply -f "$SECRET_FILE"
		else
			$kubectl --kubeconfig=$KUBE_CONFIG apply -f "$SECRET_FILE"
		fi
	elif [ "$SECRET" = "rustfs" ]; then
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG create secret generic $SECRET \
			--from-literal=RUSTFS_ACCESS_KEY='85da6aac2aba19a6dbf66034d199af599616644578306c8f7116e86f4fb0a7a3' \
			--from-literal=RUSTFS_SECRET_KEY='064f13d6b689a11459949e5d5259158230eed290780de054b50c60e1d3c130fd' \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "kafka-sasl" ]; then
		$kubectl create secret generic $SECRET \
			--from-literal=client-passwords=${DEFAULT_PASSWORD} \
			--from-literal=inter-broker-password=${DEFAULT_PASSWORD} \
			--from-literal=inter-broker-client-secret='' \
			--from-literal=controller-password=${DEFAULT_PASSWORD} \
			--from-literal=controller-client-secret='' \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "kafka-jaas" ]; then
		$kubectl create secret generic $SECRET \
			--from-literal=jaas="org.apache.kafka.common.security.plain.PlainLoginModule required username=\"user1\" password=\"$DEFAULT_PASSWORD\";" \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "git-ssh" ]; then
		ssh-keygen -q -t ed25519 -N "" -C "gitea_admin" -f "$SECRET_DIR/id_ed25519"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG create secret generic $SECRET \
			--type=kubernetes.io/ssh-auth \
			--from-file=ssh-privatekey=$SECRET_DIR/id_ed25519 \
			--from-file=ssh-publickey=$SECRET_DIR/id_ed25519.pub \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "scylladb" ]; then
		$kubectl create secret generic $SECRET \
			--from-literal=scylladb-password=${DEFAULT_PASSWORD} \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "mongodb" ]; then
		$kubectl create secret generic $SECRET \
			--from-literal=mongodb-root-password=${DEFAULT_PASSWORD} \
			--from-literal=mongodb-replica-set-key=${DEFAULT_PASSWORD} \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "nextauth" ]; then
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG create secret generic $SECRET \
			--from-literal=NEXTAUTH_SECRET="$(openssl rand -hex 32)" \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "copilotkit" ]; then
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG create secret generic $SECRET \
			--from-literal=PUBLIC_LICENSE_KEY="" \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "stripe" ]; then
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG create secret generic $SECRET \
			--from-literal=STRIPE_API_KEY="" \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "odoo" ]; then
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG create secret generic $SECRET \
			--from-literal=postgres-password=${DEFAULT_PASSWORD} \
			--from-literal=odoo-password=${DEFAULT_PASSWORD} \
			--from-literal=smtp-password='' \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "neo4j" ]; then
		$kubectl create secret generic $SECRET \
			--from-literal=password=${DEFAULT_PASSWORD} \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl apply -f "$SECRET_FILE"
	elif [ "$SECRET" = "searxng" ]; then
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG create secret generic $SECRET \
			--from-literal=SEARXNG_SECRET=${DEFAULT_PASSWORD} \
			--dry-run=client -o yaml > "$SECRET_FILE"
		$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG apply -f "$SECRET_FILE"
	fi
fi