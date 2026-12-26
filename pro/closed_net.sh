#!/bin/sh
# Run a command in a room with no network. Needs Linux, bubblewrap, socat.
# Use: sh pro/closed_net.sh MODEL_PORT COMMAND...
# For one real target: TARGET=name:port[:address] sh pro/closed_net.sh ...
# Your model stays in reach, and that target, and nothing else.
# This folder can be read inside, not changed. The agent writes in work/.
# Never run anything from work/ outside the room.
# To stop everything: kill -9 $(cat ROOM)
set -e
port=$1; shift; name=; inside=
door=$(mktemp -d)
rm -f STOP ROOM
mkdir -p work
cp /etc/hosts "$door/hosts"
model=${LLM_MODEL:-qwen3.5:4b}
url=; [ "$port" = 11434 ] || url=http://127.0.0.1:$port/v1
python3 -I pro/model_door.py "$door/model" "$port" "$model" &
helpers=$!
trap 'kill -9 $helpers 2>/dev/null; rm -rf "$door"; rm -f ROOM' EXIT
if [ -n "$TARGET" ]; then
    name=${TARGET%%:*}; rest=${TARGET#*:}
    tport=${rest%%:*}; address=${rest#"$tport"}; address=${address#:}
    # Look the name up once, here. The room cannot ask again.
    [ -n "$address" ] ||
        address=$(getent ahostsv4 "$name" | awk 'NR == 1 {print $1}')
    [ -n "$address" ] || { echo "no address for $name" >&2; exit 1; }
    # An ordinary user may not open a port below 1024, so 443 becomes 8443.
    inside=$tport; [ "$tport" -ge 1024 ] || inside=$((tport + 8000))
    echo "$name:$tport is $address; in the room use $name:$inside"
    socat UNIX-LISTEN:"$door/target",fork TCP:"$address":"$tport" &
    helpers="$helpers $!"
    echo "127.0.0.1 $name" > "$door/hosts"
    echo "127.0.0.1 localhost" >> "$door/hosts"
fi
while [ ! -S "$door/model" ]; do sleep 0.1; done
# The room holds the system's programs, its settings in /etc and this
# folder. The rest of the disk is missing, with your files, your keys and
# the sockets of Docker, SSH and other services. Settings such as
# DEEPSEEK_API_KEY stay outside too. --clearenv empties them for the
# program inside, and env -i for bwrap, which the program can look at.
env -i PATH="$PATH" bwrap --ro-bind /usr /usr --ro-bind /etc /etc --dev /dev --proc /proc \
    --ro-bind-try /bin /bin --ro-bind-try /sbin /sbin \
    --ro-bind-try /lib /lib --ro-bind-try /lib64 /lib64 \
    --tmpfs /run --tmpfs /tmp --tmpfs /var/tmp --tmpfs "$HOME" \
    --ro-bind "$PWD" "$PWD" --bind "$PWD/work" "$PWD/work" \
    --ro-bind "$door" /run/door --ro-bind "$door/hosts" /etc/hosts \
    --chdir "$PWD" --clearenv --setenv PATH "$PATH" --setenv HOME "$HOME" \
    --setenv TARGET "$name:$inside" \
    --setenv LLM_MODEL "$model" \
    ${url:+--setenv LLM_URL "$url"} \
    --unshare-net --unshare-pid --unshare-ipc --new-session \
    --die-with-parent sh -c '
    model=$1; target=$2; shift 2
    socat TCP-LISTEN:"$model",bind=127.0.0.1,fork \
        UNIX-CONNECT:/run/door/model &
    [ -z "$target" ] || socat TCP-LISTEN:"$target",bind=127.0.0.1,fork \
        UNIX-CONNECT:/run/door/target &
    "$@"' sh "$port" "$inside" "$@" &
echo $! > ROOM
wait $!
