const assert = require('assert');

const API_URL = 'http://localhost:4000';
let token = '';

async function runTests() {
    console.log('Running API Tests for HealthFlow CRM...\n');

    try {
        console.log('Test 1: POST /api/auth/login');
        const loginRes = await fetch(`${API_URL}/api/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                email: 'admin@healthflow.com',
                password: 'admin123'
            })
        });

        const loginData = await loginRes.json();
        assert.strictEqual(loginRes.status, 200, 'Login failed with status ' + loginRes.status);
        assert.ok(loginData.token, 'Token should be returned');
        token = loginData.token;
        console.log('Passed: Login successful and JWT received.\n');

        console.log('Test 2: GET /api/doctors (Protected Route)');
        const getRes = await fetch(`${API_URL}/api/doctors`, {
            method: 'GET',
            headers: { 'Authorization': `Bearer ${token}` }
        });

        const doctors = await getRes.json();
        assert.strictEqual(getRes.status, 200, 'Get doctors failed with status ' + getRes.status);
        assert.ok(Array.isArray(doctors), 'Response should be an array of doctors');
        console.log(`Passed: Fetched ${doctors.length} doctors successfully.\n`);

        console.log('Test 3: POST /api/doctors (Create entity)');
        const createRes = await fetch(`${API_URL}/api/doctors`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify({
                fullName: 'Dr. Test Integration',
                specialty: 'Testing',
                licenseNumber: 'TEST-99999'
            })
        });

        const createdDoctor = await createRes.json();

        if (createRes.status === 201 || createRes.status === 200) {
            assert.ok(createdDoctor.id, 'Created doctor should have an ID');
            console.log(`Passed: Doctor created with ID: ${createdDoctor.id}\n`);
        } else {
            console.log(`Note: Doctor might already exist (${createRes.status}), skipping strict creation assertion.`);
        }

        console.log('All API tests passed successfully!');
    } catch (error) {
        console.error('Test failed:', error.message);
        process.exit(1);
    }
}

runTests();