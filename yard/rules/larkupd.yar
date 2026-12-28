rule larkupd_script
{
    meta:
        description = "Small script that reports a host name every minute"
        author = "reader"
    strings:
        $agent = "larkupd/" ascii
        $loop  = "while true" ascii
        $name  = "$(hostname)" ascii
    condition:
        filesize < 20KB and $agent and any of ($loop, $name)
}
