# Checkin software design

This document describes the design of the 'checkin' system,
a simple application to record presence of students in the CS homework 
start room. 

## Overview

The checkin system involves software running in three hardware 
environments: 
- A barcode scanner in the homework start room is attached to a headless
  Raspberry Pi and 
  runs mostly unattended.  A program on the Pi records each scanned ID 
  to an SQLite database with a time stamp.  A periodic script on the Pi 
  copies the database to a CSV file in which each row is a student ID# 
  and timestamp.   The only sensitive or confidential information on 
  the Pi is the collection of student ID#s, which are not associated 
  with any other information beyond time stamps.  In particular, the Pi 
  does not store student names or any other student information, nor 
  does it hold credentials for access to any other host. 
- The relay machine in a faculty office periodically pulls a current 
  version of the CSV file from the Pi and pushes it to cloud storage 
  using the Microsoft Graph API.  This is accomplished with the rclone 
  Unix utility controlled by a cron job.  This is done on a host in a 
  faculty office, and not directly from the Pi, because it must hold 
  credentials for access to the cloud storage.
- The cloud storage in the initial version is a Microsoft OneDrive 
  folder accessible to involved faculty through Teams.  Since OneDrive 
  automatically versions files, we do not need to handle versioning 
  each time we transfer the CSV file.  

![Architecture overview](img/hosts-overview.svg)

## Software on the Pi

The Pi runs two Python programs, both very simple: 
- `checkin.py` is a loop that reads a barcode, extracts the student ID#, 
  and writes the student ID# and timestamp to an SQLite database. 
  checkin.py performs minimal validation, checking that there is a 9 
  digit number starting with 95.  
- `export_csv.py` copies the SQLite database to a CSV file.  It is run 
  periodically by a cron job. 

`checkin.py` begins at power-on and is restarted automatically in 
case of 
a crash.  It can be stopped and restarted manually (using ssh to create 
a shell process on the Pi).

`export_csv.py` is controlled by a cron job which is started at 
power-on. The only complication is that it must appear to execute 
atomically.  

### Accounts on the Pi

There are three accounts on the Pi: 
- TBD ... list accounts and permissions

### Files on the Pi

## Software on the relay host

Initially the relay host will be `antar.d.cs.uoregon.edu`, a small 
Linux host running on a Dell desktop computer in Michal Young's office. 
It could run on any Unix machine in Deschutes, but should have some 
physical security since it must hold an authorizing token for writing 
to a OneDrive file as well as credentials for the checkin host.  There 
is no custom Python code on the relay host, just configuration and 
credentials for `rclone` to periodically pull the current version of the 
CSV file from the Pi and write it to the cloud-accessible versioned 
file. 

[`rclone`](https://rclone.org/)  is an open source, command-line program with functionality similar to Unix `rsync`, but with built-in support for cloud service APIs including Microsoft Graph, the API for Teams files backed by OneDrive/Sharepoint.  We selected `rclone` for pulling from the Pi and pushing to cloud storage because 

https://uoregon-my.sharepoint.com/:f:/r/personal/michal_uoregon_edu/_layouts/15/onedrive.aspx?id=%2Fpersonal%2Fmichal%5Fuoregon%5Fedu%2FDocuments%2FHomework%20Room&share=cgqCydH20OElQr1JNptdIvKiEgUDun8Xfq0kx1Lnwx%5FD665zGw


  