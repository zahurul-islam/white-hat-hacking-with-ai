#!/bin/sh
# Run a command in a room with no network. Needs Linux, bubblewrap, socat.
# Use: sh pro/closed_net.sh MODEL_PORT COMMAND...
# For one real target: TARGET=name:port:address sh pro/closed_net.sh ...
# Without the address it only looks the name up, and starts nothing.
# Your model stays in reach, and that target, and nothing else.
# This folder can be read inside, not changed. Each run gets a folder of
# its own, room/NAME, and the script prints its name:
#   room/NAME/out    the only place in this folder where the agent writes
#   room/NAME/STOP   make this file to ask the program to stop
#   room/NAME/ROOM   the number to kill: kill -9 $(cat room/NAME/ROOM)
# The program inside finds this folder in the setting RUN_DIR.
# Never run anything from room/ outside the room. Your own exercises and
# recordings belong in work/, where the agent cannot write.
set -e
[ $# -ge 2 ] || { sed -n '3,4s/^# //p' "$0" >&2; exit 2; }
for tool in bwrap socat python3; do
    command -v "$tool" > /dev/null || { echo "missing: $tool" >&2; exit 1; }
done
port=$1; shift; name=; inside=; helpers=; door=; run=
finish() {      # clean up what belongs to this run, and nothing else
    [ -z "$helpers" ] || kill -9 $helpers 2>/dev/null || :
    [ -z "$door" ] || rm -rf "$door"
    [ -n "$run" ] || return 0
    rm -f "$run/ROOM" "$run/STOP"
    rmdir "$run/out" "$run" 2>/dev/null ||
        echo "the agent left files in room/${run##*/}/out" >&2
}
trap finish EXIT
trap 'exit 130' HUP INT TERM
door=$(mktemp -d)
mkdir -p room
run=$(mktemp -d "$PWD/room/XXXXXX")
mkdir "$run/out"
echo "this run: room/${run##*/}" >&2
cp /etc/hosts "$door/hosts"
model=${LLM_MODEL:-qwen3.5:4b}
url=; [ "$port" = 11434 ] || url=http://127.0.0.1:$port/v1
opened() {      # wait for a door, at most 5 seconds: its helper may end
    tries=0
    until [ -S "$door/$1" ]; do
        tries=$((tries + 1))
        if [ "$tries" -gt 50 ] || ! kill -0 "$2" 2>/dev/null; then
            echo "the door to the $1 did not open, so nothing was started" >&2
            exit 1
        fi
        sleep 0.1
    done
}
python3 -I pro/model_door.py "$door/model" "$port" "$model" &
helpers=$!
opened model $!
if [ -n "$TARGET" ]; then
    name=${TARGET%%:*}; rest=${TARGET#*:}
    tport=${rest%%:*}; address=${rest#"$tport"}; address=${address#:}
    # You compare the address with your permission before anything starts.
    if [ -z "$address" ]; then
        address=$(getent ahostsv4 "$name" | awk 'NR == 1 {print $1}')
        [ -n "$address" ] || { echo "no address for $name" >&2; exit 1; }
        echo "$name is $address today. Is it in your permission? Then use" >&2
        echo "TARGET=$name:$tport:$address" >&2
        exit 1
    fi
    # An ordinary user may not open a port below 1024, so 443 becomes 8443.
    inside=$tport; [ "$tport" -ge 1024 ] || inside=$((tport + 8000))
    echo "$name:$tport is $address; in the room use $name:$inside"
    socat UNIX-LISTEN:"$door/target",fork TCP:"$address":"$tport" &
    helpers="$helpers $!"
    opened target $!
    echo "127.0.0.1 $name" > "$door/hosts"
    echo "127.0.0.1 localhost" >> "$door/hosts"
fi
# The room holds the system's programs, its settings in /etc and this
# folder. The rest of the disk is missing, with your files, your keys and
# the sockets of Docker, SSH and other services. The other runs in room/
# are missing too. Settings such as DEEPSEEK_API_KEY stay outside.
# --clearenv empties them for the program inside, and env -i for bwrap,
# which the program can look at.
env -i PATH="$PATH" bwrap --ro-bind /usr /usr --ro-bind /etc /etc --dev /dev --proc /proc \
    --ro-bind-try /bin /bin --ro-bind-try /sbin /sbin \
    --ro-bind-try /lib /lib --ro-bind-try /lib64 /lib64 \
    --tmpfs /run --tmpfs /tmp --tmpfs /var/tmp --tmpfs "$HOME" \
    --ro-bind "$PWD" "$PWD" --tmpfs "$PWD/room" \
    --ro-bind "$run" "$run" --bind "$run/out" "$run/out" \
    --remount-ro "$PWD/room" \
    --ro-bind "$door" /run/door --ro-bind "$door/hosts" /etc/hosts \
    --chdir "$PWD" --clearenv --setenv PATH "$PATH" --setenv HOME "$HOME" \
    --setenv TARGET "$name:$inside" --setenv RUN_DIR "$run" \
    --setenv LLM_MODEL "$model" \
    ${url:+--setenv LLM_URL "$url"} \
    --unshare-net --unshare-pid --unshare-ipc --new-session \
    --die-with-parent sh -c '
    model=$1; target=$2; shift 2
    socat TCP-LISTEN:"$model",bind=127.0.0.1,fork \
        UNIX-CONNECT:/run/door/model &
    [ -z "$target" ] || socat TCP-LISTEN:"$target",bind=127.0.0.1,fork \
        UNIX-CONNECT:/run/door/target &
    for p in $model $target; do     # start only when both listen
        line=$(printf "0100007F:%04X 00000000:0000 0A" "$p"); tries=0
        until grep -q "$line" /proc/net/tcp; do
            tries=$((tries + 1))
            [ "$tries" -le 50 ] || { echo "port $p did not open" >&2; exit 1; }
            sleep 0.1
        done
    done
    "$@"' sh "$port" "$inside" "$@" &
echo $! > "$run/ROOM"
wait $!
