. ../env.sh ../
VOLUME_ID="$1"
VOLUME_NAME="csi-vol-$VOLUME_ID"
VOLUME="ceph-blockpool/$VOLUME_NAME"
VOLUME_TEMP_NAME="${VOLUME_NAME}-temp"
VOLUME_TEMP="ceph-blockpool/$VOLUME_TEMP_NAME"
VOLUME_TEMP_CHLD="${VOLUME_TEMP}@${VOLUME_NAME}"
$kubectl --kubeconfig=$EPF_MANAGEMENT_KUBE_CONFIG -n rook-ceph exec -it deploy/rook-ceph-tools -- rbd rm $VOLUME
$kubectl --kubeconfig=$EPF_MANAGEMENT_KUBE_CONFIG -n rook-ceph exec -it deploy/rook-ceph-tools -- rbd snap unprotect $VOLUME_TEMP_CHLD
$kubectl --kubeconfig=$EPF_MANAGEMENT_KUBE_CONFIG -n rook-ceph exec -it deploy/rook-ceph-tools -- rbd snap rm $VOLUME_TEMP_CHLD
$kubectl --kubeconfig=$EPF_MANAGEMENT_KUBE_CONFIG -n rook-ceph exec -it deploy/rook-ceph-tools -- rbd rm $VOLUME_TEMP