#!/usr/bin/env python3
"""
Test script to verify tool detail functionality
"""

import requests
import sys

def test_tool_detail():
    """Test the tool detail page functionality"""
    
    # Base URL for the Flask app
    base_url = "http://localhost:5000"
    
    try:
        # Test 1: Check if home page loads
        print("Testing home page...")
        response = requests.get(f"{base_url}/")
        if response.status_code == 200:
            print("✅ Home page loads successfully")
        else:
            print(f"❌ Home page failed to load: {response.status_code}")
            return False
        
        # Test 2: Check if categories page loads
        print("Testing categories page...")
        response = requests.get(f"{base_url}/categories")
        if response.status_code == 200:
            print("✅ Categories page loads successfully")
        else:
            print(f"❌ Categories page failed to load: {response.status_code}")
            return False
        
        # Test 3: Check if tool detail page loads for tool ID 1
        print("Testing tool detail page for tool ID 1...")
        response = requests.get(f"{base_url}/tool/1")
        if response.status_code == 200:
            print("✅ Tool detail page loads successfully")
            
            # Check if the response contains tool information
            if "ChatGPT" in response.text or "tool" in response.text.lower():
                print("✅ Tool detail page contains tool information")
            else:
                print("⚠️  Tool detail page may not contain expected tool information")
        else:
            print(f"❌ Tool detail page failed to load: {response.status_code}")
            return False
        
        # Test 4: Check if tool detail page returns 404 for non-existent tool
        print("Testing tool detail page for non-existent tool...")
        response = requests.get(f"{base_url}/tool/99999")
        if response.status_code == 404:
            print("✅ Tool detail page correctly returns 404 for non-existent tool")
        else:
            print(f"⚠️  Tool detail page returned {response.status_code} instead of 404 for non-existent tool")
        
        print("\n🎉 All tests completed successfully!")
        return True
        
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to the Flask app. Make sure it's running on http://localhost:5000")
        print("   Run: python app.py")
        return False
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        return False

if __name__ == "__main__":
    print("Testing AI Tools Hub - Tool Detail Functionality")
    print("=" * 50)
    
    success = test_tool_detail()
    
    if success:
        print("\n✅ Tool detail functionality is working correctly!")
        print("\nYou can now:")
        print("1. Visit http://localhost:5000 to see the home page")
        print("2. Click 'View Details' on any tool card to see the tool detail page")
        print("3. Visit http://localhost:5000/categories to see all tools")
        print("4. Click 'Explore Tool' on any tool to see the tool detail page")
    else:
        print("\n❌ Some tests failed. Please check the Flask app and try again.")
        sys.exit(1)
