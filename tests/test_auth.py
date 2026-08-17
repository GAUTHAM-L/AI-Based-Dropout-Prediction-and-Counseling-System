def test_login_page_loads(client):
    response = client.get('/login')
    assert response.status_code == 200
    assert b"Sign In" in response.data

def test_login_successful(client, auth_client):
    response = auth_client.login(email='test_admin@example.com', password='Password123')
    assert response.status_code == 200
    assert b"System Administrator" in response.data or b"Dashboard" in response.data

def test_login_failed(client, auth_client):
    response = auth_client.login(email='test_admin@example.com', password='wrongpassword')
    assert response.status_code == 200
    assert b"Invalid email or password" in response.data

def test_logout(client, auth_client):
    auth_client.login(email='test_admin@example.com', password='Password123')
    response = auth_client.logout()
    assert response.status_code == 200
    assert b"Sign In" in response.data

def test_role_protection_anonymous(client):
    response = client.get('/admin/dashboard', follow_redirects=True)
    # Anonymous redirects to login
    assert b"Sign In" in response.data

def test_role_protection_forbidden(client, auth_client):
    # Log in as counselor
    auth_client.login(email='test_counselor@example.com', password='Password123')
    response = client.get('/admin/dashboard')
    # Returns 403 Forbidden
    assert response.status_code == 403

def test_role_access_granted(client, auth_client):
    # Log in as admin
    auth_client.login(email='test_admin@example.com', password='Password123')
    response = client.get('/admin/dashboard')
    assert response.status_code == 200
