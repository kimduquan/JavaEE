. ../env.sh ../
$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG get pv -A -o jsonpath='{range .items[*]}{.spec.claimRef.name}{"\t"}{.spec.csi.volumeHandle}{"\n"}{end}' | column -t
$kubectl --kubeconfig=$EPF_CLUSTER_KUBE_CONFIG get volumesnapshotcontent -A -o jsonpath='{range .items[*]}{.spec.volumeSnapshotRef.name}{"\t"}{.status.snapshotHandle}{"\n"}{end}' | column -t

$kubectl --kubeconfig=$EPF_MANAGEMENT_KUBE_CONFIG get pv -A -o jsonpath='{range .items[*]}{.spec.claimRef.name}{"\t"}{.spec.csi.volumeHandle}{"\n"}{end}' | column -t
$kubectl --kubeconfig=$EPF_MANAGEMENT_KUBE_CONFIG get volumesnapshotcontent -A -o jsonpath='{range .items[*]}{.spec.volumeSnapshotRef.name}{"\t"}{.status.snapshotHandle}{"\n"}{end}' | column -t

$kubectl get pv -A -o jsonpath='{range .items[*]}{.spec.claimRef.name}{"\t"}{.spec.csi.volumeHandle}{"\n"}{end}' | column -t
$kubectl get volumesnapshotcontent -A -o jsonpath='{range .items[*]}{.spec.volumeSnapshotRef.name}{"\t"}{.status.snapshotHandle}{"\n"}{end}' | column -t

$kubectl --kubeconfig=$EPF_MANAGEMENT_KUBE_CONFIG -n rook-ceph exec -it deploy/rook-ceph-tools -- rbd du -p ceph-blockpool
$kubectl --kubeconfig=$EPF_MANAGEMENT_KUBE_CONFIG -n rook-ceph exec -it deploy/rook-ceph-tools -- rbd trash ls ceph-blockpool
$kubectl --kubeconfig=$EPF_MANAGEMENT_KUBE_CONFIG -n rook-ceph exec -it deploy/rook-ceph-tools -- ceph df
