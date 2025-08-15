import requests
import sys
import json
from datetime import datetime

class EcommerceAPITester:
    def __init__(self, base_url="https://clothesmart-7.preview.emergentagent.com"):
        self.base_url = base_url
        self.token = None
        self.admin_token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.user_id = None
        self.admin_user_id = None
        self.created_product_id = None
        self.cart_item_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None, use_admin=False):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if headers:
            test_headers.update(headers)
            
        # Use appropriate token
        if use_admin and self.admin_token:
            test_headers['Authorization'] = f'Bearer {self.admin_token}'
        elif self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        print(f"   Method: {method}")
        if data:
            print(f"   Data: {json.dumps(data, indent=2)}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)}")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {json.dumps(error_data, indent=2)}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test root endpoint"""
        return self.run_test("Root Endpoint", "GET", "", 200)

    def test_get_products(self):
        """Test getting all products"""
        success, response = self.run_test("Get All Products", "GET", "api/products", 200)
        if success and isinstance(response, list) and len(response) > 0:
            print(f"   Found {len(response)} products")
            return True
        return False

    def test_get_products_by_category(self):
        """Test getting products by category"""
        success1, _ = self.run_test("Get Male Products", "GET", "api/products?category=male", 200)
        success2, _ = self.run_test("Get Female Products", "GET", "api/products?category=female", 200)
        return success1 and success2

    def test_register_user(self):
        """Test user registration"""
        timestamp = datetime.now().strftime('%H%M%S')
        user_data = {
            "email": f"testuser{timestamp}@example.com",
            "password": "testpass123",
            "name": f"Test User {timestamp}"
        }
        
        success, response = self.run_test("User Registration", "POST", "api/auth/register", 200, user_data)
        if success and 'access_token' in response and 'user' in response:
            self.token = response['access_token']
            self.user_id = response['user']['id']
            print(f"   User registered with ID: {self.user_id}")
            return True
        return False

    def test_login_user(self):
        """Test user login with a new user"""
        timestamp = datetime.now().strftime('%H%M%S')
        user_data = {
            "email": f"loginuser{timestamp}@example.com",
            "password": "loginpass123",
            "name": f"Login User {timestamp}"
        }
        
        # First register the user
        success, _ = self.run_test("Register for Login Test", "POST", "api/auth/register", 200, user_data)
        if not success:
            return False
            
        # Then test login
        login_data = {
            "email": user_data["email"],
            "password": user_data["password"]
        }
        
        success, response = self.run_test("User Login", "POST", "api/auth/login", 200, login_data)
        if success and 'access_token' in response:
            print(f"   Login successful")
            return True
        return False

    def test_admin_login(self):
        """Test admin login"""
        admin_data = {
            "email": "admin@example.com",
            "password": "admin123"
        }
        
        success, response = self.run_test("Admin Login", "POST", "api/auth/login", 200, admin_data)
        if success and 'access_token' in response and 'user' in response:
            self.admin_token = response['access_token']
            self.admin_user_id = response['user']['id']
            if response['user']['role'] == 'admin':
                print(f"   Admin logged in successfully")
                return True
        return False

    def test_cart_operations(self):
        """Test cart operations (requires authentication)"""
        if not self.token:
            print("❌ No user token available for cart tests")
            return False
            
        # First get products to add to cart
        success, products = self.run_test("Get Products for Cart", "GET", "api/products", 200)
        if not success or not products:
            return False
            
        product_id = products[0]['id']
        
        # Test getting empty cart
        success1, _ = self.run_test("Get Empty Cart", "GET", "api/cart", 200)
        
        # Test adding item to cart
        cart_item = {
            "product_id": product_id,
            "quantity": 2,
            "size": "M",
            "color": "Black"
        }
        
        success2, _ = self.run_test("Add to Cart", "POST", "api/cart", 200, cart_item)
        
        # Test getting cart with items
        success3, cart_response = self.run_test("Get Cart with Items", "GET", "api/cart", 200)
        if success3 and cart_response and len(cart_response) > 0:
            self.cart_item_id = cart_response[0]['id']
            print(f"   Cart item ID: {self.cart_item_id}")
        
        # Test updating cart item
        success4 = True
        if self.cart_item_id:
            success4, _ = self.run_test("Update Cart Item", "PUT", f"api/cart/{self.cart_item_id}?quantity=3", 200)
        
        # Test removing cart item
        success5 = True
        if self.cart_item_id:
            success5, _ = self.run_test("Remove Cart Item", "DELETE", f"api/cart/{self.cart_item_id}", 200)
        
        return success1 and success2 and success3 and success4 and success5

    def test_admin_product_operations(self):
        """Test admin product operations"""
        if not self.admin_token:
            print("❌ No admin token available for admin tests")
            return False
            
        # Test creating product
        new_product = {
            "name": "Test Product",
            "description": "This is a test product created by API test",
            "price": 99.99,
            "category": "male",
            "image_url": "https://images.unsplash.com/photo-1602810320073-1230c46d89d4",
            "sizes": ["S", "M", "L"],
            "colors": ["Black", "White"],
            "stock": 50
        }
        
        success1, response = self.run_test("Create Product (Admin)", "POST", "api/products", 200, new_product, use_admin=True)
        if success1 and 'id' in response:
            self.created_product_id = response['id']
            print(f"   Created product with ID: {self.created_product_id}")
        
        # Test updating product
        success2 = True
        if self.created_product_id:
            updated_product = new_product.copy()
            updated_product['price'] = 89.99
            updated_product['name'] = "Updated Test Product"
            
            success2, _ = self.run_test("Update Product (Admin)", "PUT", f"api/products/{self.created_product_id}", 200, updated_product, use_admin=True)
        
        # Test getting specific product
        success3 = True
        if self.created_product_id:
            success3, _ = self.run_test("Get Specific Product", "GET", f"api/products/{self.created_product_id}", 200)
        
        # Test deleting product
        success4 = True
        if self.created_product_id:
            success4, _ = self.run_test("Delete Product (Admin)", "DELETE", f"api/products/{self.created_product_id}", 200, use_admin=True)
        
        return success1 and success2 and success3 and success4

    def test_unauthorized_access(self):
        """Test unauthorized access to protected endpoints"""
        # Save current token
        temp_token = self.token
        self.token = None
        
        # Test accessing cart without token
        success1, _ = self.run_test("Unauthorized Cart Access", "GET", "api/cart", 401)
        
        # Test adding to cart without token
        cart_item = {
            "product_id": "test-id",
            "quantity": 1,
            "size": "M",
            "color": "Black"
        }
        success2, _ = self.run_test("Unauthorized Add to Cart", "POST", "api/cart", 401, cart_item)
        
        # Test creating product without admin token
        new_product = {
            "name": "Unauthorized Product",
            "description": "This should fail",
            "price": 99.99,
            "category": "male",
            "image_url": "https://example.com/image.jpg",
            "sizes": ["S"],
            "colors": ["Black"],
            "stock": 10
        }
        success3, _ = self.run_test("Unauthorized Product Creation", "POST", "api/products", 401, new_product)
        
        # Restore token
        self.token = temp_token
        
        return success1 and success2 and success3

def main():
    print("🚀 Starting E-commerce API Tests")
    print("=" * 50)
    
    tester = EcommerceAPITester()
    
    # Test sequence
    tests = [
        ("Root Endpoint", tester.test_root_endpoint),
        ("Get Products", tester.test_get_products),
        ("Get Products by Category", tester.test_get_products_by_category),
        ("User Registration", tester.test_register_user),
        ("User Login", tester.test_login_user),
        ("Admin Login", tester.test_admin_login),
        ("Cart Operations", tester.test_cart_operations),
        ("Admin Product Operations", tester.test_admin_product_operations),
        ("Unauthorized Access", tester.test_unauthorized_access),
    ]
    
    failed_tests = []
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            if not test_func():
                failed_tests.append(test_name)
                print(f"❌ {test_name} FAILED")
            else:
                print(f"✅ {test_name} PASSED")
        except Exception as e:
            failed_tests.append(test_name)
            print(f"❌ {test_name} FAILED with exception: {str(e)}")
    
    # Print final results
    print(f"\n{'='*50}")
    print(f"📊 FINAL RESULTS")
    print(f"{'='*50}")
    print(f"Tests passed: {tester.tests_passed}/{tester.tests_run}")
    print(f"Success rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    if failed_tests:
        print(f"\n❌ Failed test categories:")
        for test in failed_tests:
            print(f"   - {test}")
    else:
        print(f"\n🎉 All test categories passed!")
    
    return 0 if len(failed_tests) == 0 else 1

if __name__ == "__main__":
    sys.exit(main())