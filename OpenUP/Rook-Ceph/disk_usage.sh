. ../env.sh ../
$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG get pv -A -o jsonpath='{range .items[*]}{.spec.claimRef.namespace}{"\t"}{.spec.claimRef.name}{"\t"}{.metadata.name}{"\t"}{.spec.csi.volumeHandle}{"\n"}{end}' | column -t
$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG get volumesnapshotcontent -A -o jsonpath='{range .items[*]}{.spec.volumeSnapshotRef.namespace}{"\t"}{.spec.volumeSnapshotRef.name}{"\t"}{.metadata.name}{"\t"}{.status.snapshotHandle}{"\n"}{end}' | column -t

$kubectl --kubeconfig=$EPF_MANAGEMENT_KUBE_CONFIG get pv -A -o jsonpath='{range .items[*]}{.spec.claimRef.namespace}{"\t"}{.spec.claimRef.name}{"\t"}{.metadata.name}{"\t"}{.spec.csi.volumeHandle}{"\n"}{end}' | column -t
$kubectl --kubeconfig=$EPF_MANAGEMENT_KUBE_CONFIG get volumesnapshotcontent -A -o jsonpath='{range .items[*]}{.spec.volumeSnapshotRef.namespace}{"\t"}{.spec.volumeSnapshotRef.name}{"\t"}{.metadata.name}{"\t"}{.status.snapshotHandle}{"\n"}{end}' | column -t

$kubectl get pv -A -o jsonpath='{range .items[*]}{.spec.claimRef.namespace}{"\t"}{.spec.claimRef.name}{"\t"}{.metadata.name}{"\t"}{.spec.csi.volumeHandle}{"\n"}{end}' | column -t
$kubectl get volumesnapshotcontent -A -o jsonpath='{range .items[*]}{.spec.volumeSnapshotRef.namespace}{"\t"}{.spec.volumeSnapshotRef.name}{"\t"}{.metadata.name}{"\t"}{.status.snapshotHandle}{"\n"}{end}' | column -t

$kubectl --kubeconfig=$EPF_MANAGEMENT_KUBE_CONFIG -n rook-ceph exec -it deploy/rook-ceph-tools -- rbd du -p ceph-blockpool