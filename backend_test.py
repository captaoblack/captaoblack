#!/usr/bin/env python3
"""
Bitcoin Dashboard Backend API Testing
Tests all backend endpoints for the Bitcoin Dashboard application
"""

import requests
import json
import uuid
from datetime import datetime, timedelta
import time

# Get backend URL from environment
BACKEND_URL = "https://bitcoin-tracker-11.preview.emergentagent.com/api"

class BitcoinDashboardTester:
    def __init__(self):
        self.base_url = BACKEND_URL
        self.created_purchases = []  # Track created purchases for cleanup
        
    def test_bitcoin_price_api(self):
        """Test GET /api/bitcoin-price endpoint"""
        print("\n=== Testing Bitcoin Price API ===")
        try:
            response = requests.get(f"{self.base_url}/bitcoin-price", timeout=30)
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Response: {json.dumps(data, indent=2)}")
                
                # Validate response structure
                required_fields = ['price_usd', 'last_updated']
                for field in required_fields:
                    if field not in data:
                        print(f"❌ Missing required field: {field}")
                        return False
                
                # Validate data types
                if not isinstance(data['price_usd'], (int, float)) or data['price_usd'] <= 0:
                    print(f"❌ Invalid price_usd: {data['price_usd']}")
                    return False
                
                if not isinstance(data['last_updated'], str):
                    print(f"❌ Invalid last_updated format: {data['last_updated']}")
                    return False
                
                print(f"✅ Bitcoin Price API working - Current price: ${data['price_usd']:,.2f}")
                return True
            else:
                print(f"❌ Bitcoin Price API failed with status {response.status_code}")
                print(f"Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Bitcoin Price API error: {str(e)}")
            return False
    
    def test_create_purchase(self, purchase_data):
        """Test POST /api/purchases endpoint"""
        print(f"\n=== Testing Create Purchase ===")
        try:
            response = requests.post(
                f"{self.base_url}/purchases", 
                json=purchase_data,
                timeout=30
            )
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Response: {json.dumps(data, indent=2)}")
                
                # Validate response structure
                required_fields = ['id', 'data_compra', 'valor_usd', 'quantidade_satoshi', 'created_at']
                for field in required_fields:
                    if field not in data:
                        print(f"❌ Missing required field: {field}")
                        return False, None
                
                # Validate data matches input
                if data['data_compra'] != purchase_data['data_compra']:
                    print(f"❌ data_compra mismatch: {data['data_compra']} != {purchase_data['data_compra']}")
                    return False, None
                
                if data['valor_usd'] != purchase_data['valor_usd']:
                    print(f"❌ valor_usd mismatch: {data['valor_usd']} != {purchase_data['valor_usd']}")
                    return False, None
                
                if data['quantidade_satoshi'] != purchase_data['quantidade_satoshi']:
                    print(f"❌ quantidade_satoshi mismatch: {data['quantidade_satoshi']} != {purchase_data['quantidade_satoshi']}")
                    return False, None
                
                # Track for cleanup
                self.created_purchases.append(data['id'])
                print(f"✅ Purchase created successfully with ID: {data['id']}")
                return True, data['id']
            else:
                print(f"❌ Create Purchase failed with status {response.status_code}")
                print(f"Response: {response.text}")
                return False, None
                
        except Exception as e:
            print(f"❌ Create Purchase error: {str(e)}")
            return False, None
    
    def test_get_purchases(self):
        """Test GET /api/purchases endpoint"""
        print(f"\n=== Testing Get All Purchases ===")
        try:
            response = requests.get(f"{self.base_url}/purchases", timeout=30)
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Found {len(data)} purchases")
                
                if len(data) > 0:
                    print(f"Sample purchase: {json.dumps(data[0], indent=2)}")
                    
                    # Validate structure of first purchase
                    required_fields = ['id', 'data_compra', 'valor_usd', 'quantidade_satoshi', 'created_at']
                    for field in required_fields:
                        if field not in data[0]:
                            print(f"❌ Missing required field in purchase: {field}")
                            return False
                
                print(f"✅ Get Purchases working - Retrieved {len(data)} purchases")
                return True
            else:
                print(f"❌ Get Purchases failed with status {response.status_code}")
                print(f"Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Get Purchases error: {str(e)}")
            return False
    
    def test_delete_purchase(self, purchase_id):
        """Test DELETE /api/purchases/{id} endpoint"""
        print(f"\n=== Testing Delete Purchase ===")
        try:
            response = requests.delete(f"{self.base_url}/purchases/{purchase_id}", timeout=30)
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Response: {json.dumps(data, indent=2)}")
                
                if 'message' in data:
                    print(f"✅ Purchase deleted successfully: {data['message']}")
                    # Remove from tracking list
                    if purchase_id in self.created_purchases:
                        self.created_purchases.remove(purchase_id)
                    return True
                else:
                    print(f"❌ Delete response missing message field")
                    return False
            else:
                print(f"❌ Delete Purchase failed with status {response.status_code}")
                print(f"Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Delete Purchase error: {str(e)}")
            return False
    
    def test_dashboard_data(self):
        """Test GET /api/dashboard-data endpoint"""
        print(f"\n=== Testing Dashboard Data API ===")
        try:
            response = requests.get(f"{self.base_url}/dashboard-data", timeout=30)
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Response: {json.dumps(data, indent=2)}")
                
                # Validate response structure
                required_fields = [
                    'bitcoin_price', 'total_purchases', 'total_invested_usd', 
                    'total_satoshi', 'current_value_usd', 'profit_loss_usd', 
                    'profit_loss_percentage', 'purchases'
                ]
                for field in required_fields:
                    if field not in data:
                        print(f"❌ Missing required field: {field}")
                        return False
                
                # Validate data types and logic
                if not isinstance(data['bitcoin_price'], (int, float)) or data['bitcoin_price'] <= 0:
                    print(f"❌ Invalid bitcoin_price: {data['bitcoin_price']}")
                    return False
                
                if not isinstance(data['total_purchases'], int) or data['total_purchases'] < 0:
                    print(f"❌ Invalid total_purchases: {data['total_purchases']}")
                    return False
                
                if not isinstance(data['purchases'], list):
                    print(f"❌ Invalid purchases format: {type(data['purchases'])}")
                    return False
                
                # Validate calculations if there are purchases
                if data['total_purchases'] > 0:
                    calculated_invested = sum(p['valor_usd'] for p in data['purchases'])
                    calculated_satoshi = sum(p['quantidade_satoshi'] for p in data['purchases'])
                    
                    if abs(data['total_invested_usd'] - calculated_invested) > 0.01:
                        print(f"❌ total_invested_usd calculation error: {data['total_invested_usd']} != {calculated_invested}")
                        return False
                    
                    if data['total_satoshi'] != calculated_satoshi:
                        print(f"❌ total_satoshi calculation error: {data['total_satoshi']} != {calculated_satoshi}")
                        return False
                    
                    # Validate current value calculation (satoshi to BTC to USD)
                    expected_btc = calculated_satoshi / 100000000
                    expected_current_value = expected_btc * data['bitcoin_price']
                    if abs(data['current_value_usd'] - expected_current_value) > 0.01:
                        print(f"❌ current_value_usd calculation error: {data['current_value_usd']} != {expected_current_value}")
                        return False
                    
                    # Validate profit/loss calculation
                    expected_profit_loss = expected_current_value - calculated_invested
                    if abs(data['profit_loss_usd'] - expected_profit_loss) > 0.01:
                        print(f"❌ profit_loss_usd calculation error: {data['profit_loss_usd']} != {expected_profit_loss}")
                        return False
                
                print(f"✅ Dashboard Data API working")
                print(f"   Bitcoin Price: ${data['bitcoin_price']:,.2f}")
                print(f"   Total Purchases: {data['total_purchases']}")
                print(f"   Total Invested: ${data['total_invested_usd']:,.2f}")
                print(f"   Current Value: ${data['current_value_usd']:,.2f}")
                print(f"   Profit/Loss: ${data['profit_loss_usd']:,.2f} ({data['profit_loss_percentage']:.2f}%)")
                return True
            else:
                print(f"❌ Dashboard Data API failed with status {response.status_code}")
                print(f"Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Dashboard Data API error: {str(e)}")
            return False
    
    def cleanup_test_data(self):
        """Clean up any test purchases created during testing"""
        print(f"\n=== Cleaning up test data ===")
        for purchase_id in self.created_purchases[:]:  # Copy list to avoid modification during iteration
            try:
                response = requests.delete(f"{self.base_url}/purchases/{purchase_id}", timeout=30)
                if response.status_code == 200:
                    print(f"✅ Cleaned up purchase {purchase_id}")
                    self.created_purchases.remove(purchase_id)
                else:
                    print(f"⚠️ Failed to cleanup purchase {purchase_id}")
            except Exception as e:
                print(f"⚠️ Error cleaning up purchase {purchase_id}: {str(e)}")
    
    def run_comprehensive_test(self):
        """Run all backend API tests"""
        print("🚀 Starting Bitcoin Dashboard Backend API Tests")
        print(f"Backend URL: {self.base_url}")
        
        results = {
            'bitcoin_price': False,
            'create_purchase': False,
            'get_purchases': False,
            'delete_purchase': False,
            'dashboard_data': False
        }
        
        # Test 1: Bitcoin Price API
        results['bitcoin_price'] = self.test_bitcoin_price_api()
        
        # Test 2: Create Purchase (multiple realistic purchases)
        test_purchases = [
            {
                "data_compra": "2024-01-15T10:30:00Z",
                "valor_usd": 1500.00,
                "quantidade_satoshi": 3500000  # 0.035 BTC
            },
            {
                "data_compra": "2024-02-20T14:45:00Z", 
                "valor_usd": 2000.00,
                "quantidade_satoshi": 4200000  # 0.042 BTC
            },
            {
                "data_compra": "2024-03-10T09:15:00Z",
                "valor_usd": 800.00,
                "quantidade_satoshi": 1250000  # 0.0125 BTC
            }
        ]
        
        create_success = True
        purchase_ids = []
        
        for i, purchase in enumerate(test_purchases):
            success, purchase_id = self.test_create_purchase(purchase)
            if success and purchase_id:
                purchase_ids.append(purchase_id)
            else:
                create_success = False
                break
        
        results['create_purchase'] = create_success
        
        # Test 3: Get All Purchases
        results['get_purchases'] = self.test_get_purchases()
        
        # Test 4: Dashboard Data (with purchases)
        results['dashboard_data'] = self.test_dashboard_data()
        
        # Test 5: Delete Purchase
        if purchase_ids:
            # Test deleting one purchase
            delete_success = self.test_delete_purchase(purchase_ids[0])
            results['delete_purchase'] = delete_success
        
        # Clean up remaining test data
        self.cleanup_test_data()
        
        # Final Results Summary
        print(f"\n{'='*50}")
        print("🏁 FINAL TEST RESULTS")
        print(f"{'='*50}")
        
        all_passed = True
        for test_name, passed in results.items():
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"{test_name.replace('_', ' ').title()}: {status}")
            if not passed:
                all_passed = False
        
        print(f"\n{'='*50}")
        if all_passed:
            print("🎉 ALL TESTS PASSED! Backend API is working correctly.")
        else:
            print("⚠️ SOME TESTS FAILED! Check the detailed output above.")
        print(f"{'='*50}")
        
        return results

def main():
    """Main test execution"""
    tester = BitcoinDashboardTester()
    return tester.run_comprehensive_test()

if __name__ == "__main__":
    main()