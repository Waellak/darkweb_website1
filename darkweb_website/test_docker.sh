#!/bin/bash
if docker ps &>/dev/null; then
    echo "✓ Docker accessible without sudo"
    docker stats --no-stream
else
    echo "✗ Need sudo for docker"
    sudo docker stats --no-stream
fi
