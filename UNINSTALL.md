# Rollback and removal

Pause playback in OwnTone. Stop the controller first, then the volume service and bridge:

```sh
systemctl --user disable --now echo-reconnect.timer echo-volume-sync.service
systemctl --user stop echo-reconnect.service echo-audio.service
```

Disconnect the Echo using your real MAC. Remove only the files installed by this repository using `bash uninstall.sh`. The helper keeps the local settings for reference and does not touch Docker, Bluetooth pairing, lingering, or GDM.

To remove the OwnTone speaker, edit the existing owntone.conf and remove only the added FIFO block. Alternatively restore your timestamped backup if no other changes have been made since. Restart only the OwnTone container. Once no process is using the FIFO, remove it if desired (verify it is a pipe first).

If you added the WirePlumber overrides solely for this project, remove only those specific files after verifying their content. Restart the user WirePlumber service and, at a convenient time, GDM if applicable. Restarting GDM can log out local desktop users.

Do not disable lingering if other user services rely on it. Do not unpair Bluetooth devices unless you intend to remove their saved pairing. Existing HomePod/AirPlay configuration, media files and Navidrome should remain untouched.
