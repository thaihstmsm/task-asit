#!/usr/bin/env python3
"""
Database initialization script
"""
import os
import sys
from dotenv import load_dotenv

# Add backend root to path
CURRENT_DIR = os.path.dirname(__file__)
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

def init_database():
    """Initialize database with tables"""
    print("🚀 Initializing Database...")
    
    try:
        from infrastructure.db import engine, Base
        # Import specific models instead of wildcard import
        from infrastructure.db.models import LeaveType, Employee
        
        print("✅ Database models imported successfully")
        
        # Create all tables
        print("📋 Creating database tables...")
        Base.metadata.create_all(bind=engine)
        print("✅ All tables created successfully")
        
        # Seed initial data
        print("🌱 Seeding initial data...")
        from infrastructure.db import SessionLocal
        from infrastructure.db.models import seed_reference_data
        
        db = SessionLocal()
        try:
            seed_reference_data(db)
            print("✅ Initial data seeded successfully")
        finally:
            db.close()
        
        return True
        
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        return False

def check_database_status():
    """Check current database status"""
    print("🔍 Checking Database Status...")
    
    try:
        from infrastructure.db import engine
        
        with engine.connect() as connection:
            # Check if tables exist
            result = connection.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name
            """)
            tables = [row[0] for row in result.fetchall()]
            
            if tables:
                print(f"✅ Found {len(tables)} tables: {', '.join(tables)}")
                return True
            else:
                print("⚠️ No tables found in database")
                return False
                
    except Exception as e:
        print(f"❌ Cannot check database status: {e}")
        return False

def main():
    """Main initialization function"""
    print("=" * 50)
    print("Database Initialization Script")
    print("=" * 50)
    
    # Load environment variables
    load_dotenv()
    
    # Check if database is accessible
    if not check_database_status():
        print("\n🔧 Database not accessible. Please check:")
        print("   1. PostgreSQL is running")
        print("   2. Database 'msm_digio' exists")
        print("   3. User 'msm_digio' has proper permissions")
        print("   4. Connection details in .env file")
        return False
    
    # Initialize database
    if init_database():
        print("\n🎉 Database initialization completed successfully!")
        print("\n📝 Next steps:")
        print("   1. Test the application: python services_api/main.py")
        print("   2. Test LangGraph integration: python test_langgraph_integration.py")
        return True
    else:
        print("\n❌ Database initialization failed!")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
