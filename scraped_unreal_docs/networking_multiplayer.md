# Networking and Multiplayer

**Source:** https://dev.epicgames.com/documentation/en-us/unreal-engine/networking-and-multiplayer-in-unreal-engine

**Extracted:** 502.412857611

---

Modern multiplayer experiences require synchronizing vast amounts of data between large numbers of clients spread around the world. What data you send and how you send it is extremely important to providing a compelling experience to users since it can drastically affect how your project performs and feels. In Unreal Engine (UE), Replication is the name for the process of synchronizing data and procedure calls between clients and servers. The Replication system provides a higher-level abstraction along with low-level customization to make it easier to deal with all the various situations you might encounter when creating a project designed for multiple simultaneous users.



## Basics

Networking Overview

Learn about networking in Unreal Engine including fundamental concepts and the available replication systems.

Multiplayer Programming Quick Start

Create a simple multiplayer game in C++.



## Managing Sessions

Travelling in Multiplayer

An overview of how travelling works in multiplayer.



## Network Multiplayer Programming

Actor Network Dormancy

Optimize your multiplayer game by effectively using dormancy.

Replicate Actor Properties

Property replication, conditional replication, custom conditions, and object references.

Actor Component Replication

Learn how to replicate actor-owned components.

Object Replication

Learn how to replicate UObjects.

Online Beacons

Mechanism for lightweight interactions between servers and clients.



## Iris Replication System

Introduction to Iris

Learn about the design and components of Iris as well as how to configure your project to use Iris.

Migrate to Iris

Learn what has changed between the existing replication systems and Iris.

Components of Iris

Learn more about the primary components of the Iris replication system and how to use them.

Glossary of Iris Terms

Glossary page for Iris terminology.



## Replication Graph

Replication GraphOverview of the Replication Graph feature and Replication Graph Nodes.



## Replay System

Replay SystemOverview of the Replay system for recording and playback of gameplay



## Deploying Multiplayer Games

Using Steam Sockets

How to enable the Steam network protocol layer for Unreal Engine projects.



## Debugging and Optimization

Logging

An overview of Logging for Network Games.

Console Commands

Specify networking settings and obtain valuable debug information at runtime.

Testing Multiplayer

Set up the Unreal Editor for testing multiplayer games.

Debugging Guide

Testing and Debugging Networked Games in Unreal.

Network Emulation

Emulate network packet lag and loss in Unreal Engine.

Network Profiler

Analyze network traffic and performance information captured at runtime.

Performance and Bandwidth Tips

Some tips for optimizing the performance and bandwidth usage of Actor replication.

Oodle NetworkAn overview of using Oodle Network to improve streaming performance for your project.



## Tutorials and Examples

Setting Up Dedicated Servers

Set up and run a dedicated server for your project.
