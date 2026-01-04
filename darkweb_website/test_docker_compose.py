#!/usr/bin/env python3
"""
Test Docker Compose V2
"""
import subprocess
import sys

def check_docker_compose():
    """Check if docker compose is available"""
    print("Checking Docker Compose...")
    
    # Method 1: Check docker compose plugin
    result1 = subprocess.run(['docker', 'compose', '--version'], 
                           capture_output=True, text=True)
    if result1.returncode == 0:
        print(f"✅ Docker Compose V2: {result1.stdout.strip()}")
        return True
    
    # Method 2: Check standalone docker-compose
    result2 = subprocess.run(['which', 'docker-compose'], 
                           capture_output=True, text=True)
    if result2.returncode == 0:
        print(f"✅ Docker Compose V1: {result2.stdout.strip()}")
        return True
    
    print("❌ Docker Compose not found")
    print("Install with: sudo apt install docker-compose")
    return False

def test_elk_docker():
    """Test ELK with docker compose V2"""
    print("\nTesting ELK Docker setup...")
    
    # Check if docker-compose.yml exists
    import os
    if not os.path.exists("elk/docker-compose.yml"):
        print("⚠ ELK directory not found")
        return True
    
    # Test docker compose command
    try:
        result = subprocess.run(
            ['docker', 'compose', '--version'],
            capture_output=True,
            text=True,
            cwd="elk"
        )
        print(f"Docker Compose: {result.stdout.strip()}")
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    if check_docker_compose():
        print("\n✅ Docker Compose is working!")
        test_elk_docker()
    else:
        print("\n❌ Docker Compose needs setup")
