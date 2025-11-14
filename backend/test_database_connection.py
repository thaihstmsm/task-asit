#!/usr/bin/env python3
"""
Test script for database connection
"""
import os
import sys
from dotenv import load_dotenv

# Add backend root to path
CURRENT_DIR = os.path.dirname(__file__)
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

def test_database_connection():
    """Test database connection"""
    print("🧪 Testing Database Connection...")
    
    try:
        from infrastructure.db import engine, SessionLocal
        
        # Test connection
        with engine.connect() as connection:
            result = connection.execute("SELECT version()")
            version = result.fetchone()[0]
            print(f"✅ Database connected successfully!")
            print(f"   PostgreSQL version: {version}")
            
            # Test if database exists and has tables
            result = connection.execute("SELECT current_database()")
            db_name = result.fetchone()[0]
            print(f"   Current database: {db_name}")
            
            # Test if tables exist
            result = connection.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name
            """)
            tables = [row[0] for row in result.fetchall()]
            
            if tables:
                print(f"   Tables found: {', '.join(tables)}")
            else:
                print("   No tables found in database")
            
            return True
            
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False

def test_session_creation():
    """Test if we can create database sessions"""
    print("🧪 Testing Session Creation...")
    
    try:
        from infrastructure.db import SessionLocal
        
        # Test session creation
        db = SessionLocal()
        print("✅ Database session created successfully")
        
        # Test basic query
        result = db.execute("SELECT 1 as test")
        test_value = result.fetchone()[0]
        assert test_value == 1
        print("✅ Basic query executed successfully")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"❌ Session creation failed: {e}")
        return False

def test_environment_variables():
    """Test environment variables"""
    print("🧪 Testing Environment Variables...")
    
    load_dotenv()
    
    required_vars = [
        "DATABASE_URL",
        "DB_HOST", 
        "DB_PORT",
        "DB_NAME",
        "DB_USER",
        "DB_PASSWORD"
    ]
    
    missing_vars = []
    for var in required_vars:
        value = os.getenv(var)
        if value:
            # Mask password in output
            if "PASSWORD" in var:
                print(f"   {var}: {'*' * len(value)}")
            else:
                print(f"   {var}: {value}")
        else:
            missing_vars.append(var)
            print(f"   {var}: ❌ NOT SET")
    
    if missing_vars:
        print(f"⚠️ Missing environment variables: {', '.join(missing_vars)}")
        return False
    else:
        print("✅ All environment variables are set")
        return True

def main():
    """Run all database tests"""
    print("🚀 Starting Database Connection Tests")
    print("=" * 50)
    
    tests = [
        ("Environment Variables Test", test_environment_variables),
        ("Database Connection Test", test_database_connection),
        ("Session Creation Test", test_session_creation),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{test_name}:")
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 Database Test Results Summary:")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {test_name}: {status}")
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All database tests passed! Connection is working correctly.")
        print("\n📝 Next steps:")
        print("   1. Create your .env file with the database credentials")
        print("   2. Run the application: python services_api/main.py")
        print("   3. Test the LangGraph integration")
    else:
        print("⚠️ Some database tests failed. Check the output above for details.")
        print("\n🔧 Troubleshooting tips:")
        print("   1. Make sure PostgreSQL is running on localhost:5432")
        print("   2. Verify username 'msm_digio' and password 'Thu234567'")
        print("   3. Check if database 'msm_digio' exists")
        print("   4. Ensure PostgreSQL accepts connections from localhost")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
