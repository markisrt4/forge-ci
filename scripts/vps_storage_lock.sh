# Shared storage lock. Open the existing inode without truncating it.
forge_storage_lock() {
    local mode=$1
    exec 8</srv/forge-ci/storage.lock || return 1
    case "$mode" in
        shared) flock -s 8 ;;
        exclusive) flock -x 8 ;;
        try-exclusive) flock -xn 8 ;;
        *) return 2 ;;
    esac
}

# Acquire workload before storage; retain both descriptors until cleanup exits.
forge_workload_lock() {
    exec 7</srv/forge-ci/workload.lock || return 1
    case "$1" in
        exclusive) flock -x 7 ;;
        try-exclusive) flock -xn 7 ;;
        *) return 2 ;;
    esac
}
