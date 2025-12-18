# Scripts - MaxiKash API

## 📋 Available Scripts

### `generate_postman.py`

Generates a Postman collection from the FastAPI OpenAPI schema with pre-configured RBAC headers.

#### Usage

```bash
# From project root
python scripts/generate_postman.py
```

This will create `postman/collection.json` that you can import into Postman.

#### Features

- ✅ Automatic collection generation from OpenAPI schema
- ✅ Pre-configured RBAC filter headers for different user roles
- ✅ Request/response documentation from Pydantic schemas
- ✅ Example request bodies with proper validation
- ✅ Query parameter documentation with constraints

## 🔐 RBAC Variables in Postman

The generated collection includes several pre-configured RBAC filter variables:

### Default Variables

| Variable Name | Username | Hierarchy Level | Data Scope | Description |
|--------------|----------|----------------|------------|-------------|
| `rbac_filters` | `juan.perez` | 8 | `personal_clients` | **Default**: Promoter - only sees own data |
| `rbac_filters_director` | `director` | 1 | `all_data` | Director - full access to all data |
| `rbac_filters_regional` | `regional.manager` | 4 | `regional_data` | Regional Manager - regional data access |
| `rbac_filters_supervisor` | `supervisor` | 6 | `team_data` | Supervisor - team data access |

### How to Use Different Roles

1. **Default (Promoter - Level 8)**:
   - All requests use `{{rbac_filters}}` by default
   - This simulates a promoter who only sees their own ofertas

2. **Test as Director (Full Access)**:
   - Change the `X-RBAC-Filters` header value to `{{rbac_filters_director}}`
   - Or temporarily set `rbac_filters` = `{{rbac_filters_director}}` in variables

3. **Test as Regional Manager**:
   - Use `{{rbac_filters_regional}}`

4. **Test as Supervisor**:
   - Use `{{rbac_filters_supervisor}}`

### Creating Custom RBAC Filters

If you need to test with different users, create a custom RBAC filter:

1. Create JSON with user context:
```json
{
  "username": "your.username",
  "hierarchy_level": 8,
  "data_scope": "personal_clients",
  "geographic_scope": "single_branch",
  "role_ids": [4]
}
```

2. Base64 encode it:
```bash
# Using command line
echo '{"username":"your.username","hierarchy_level":8,"data_scope":"personal_clients","geographic_scope":"single_branch","role_ids":[4]}' | base64
```

3. Use the encoded value in the `X-RBAC-Filters` header

### Example: Testing Different Access Levels

#### Scenario 1: Promoter sees only their own ofertas

Request:
```
GET /api/v1/ofertas?etapa=Captura
X-RBAC-Filters: {{rbac_filters}}  // juan.perez, level 8
```

Response will only include ofertas created by `juan.perez`.

#### Scenario 2: Director sees all ofertas

Request:
```
GET /api/v1/ofertas?etapa=Captura
X-RBAC-Filters: {{rbac_filters_director}}  // director, level 1
```

Response includes ALL ofertas regardless of creator.

## 🔧 Customizing the Script

### Adding New RBAC Presets

Edit `generate_postman.py` and add new variables:

```python
{
    "key": "rbac_filters_analyst",
    "value": create_rbac_filter("analyst", 7, "functional_area"),
    "type": "string",
    "description": "Level 7 Analyst"
}
```

### Modifying RBAC Filter Structure

Update the `create_rbac_filter()` function:

```python
def create_rbac_filter(username: str, hierarchy_level: int, data_scope: str) -> str:
    rbac_data = {
        "username": username,
        "hierarchy_level": hierarchy_level,
        "data_scope": data_scope,
        "geographic_scope": "single_branch",
        "role_ids": [4],
        # Add custom fields here
        "custom_field": "value"
    }
    json_str = json.dumps(rbac_data)
    encoded = base64.b64encode(json_str.encode()).decode()
    return encoded
```

## 📚 Related Documentation

- **RBAC Implementation**: See `/docs/RBAC_IMPLEMENTATION_SUMMARY.md`
- **Architecture**: See `/docs/ARCHITECTURE.md`
- **API Schemas**: See `/app/schemas/`

## 🧪 Testing Workflow

1. Generate Postman collection:
   ```bash
   python scripts/generate_postman.py
   ```

2. Import `postman/collection.json` into Postman

3. Test with different roles:
   - Set `base_url` to your API URL (default: `http://localhost:8000`)
   - Use different `rbac_filters_*` variables to test access control
   - Verify responses match expected RBAC rules

4. Verify RBAC filtering:
   - Check `filters_applied` in responses
   - Confirm data matches user's hierarchy level
   - Test edge cases (access denied, etc.)

## 💡 Tips

- **Environment-specific testing**: Create separate Postman environments for dev/staging/prod
- **Save example responses**: Use Postman's "Save Response" feature to document expected behavior
- **Automate tests**: Use Postman's test scripts to validate RBAC rules automatically
- **Collection variables**: Modify `rbac_filters` to quickly switch between user contexts

## 🚨 Security Notes

⚠️ **Important**: These RBAC filters are for **development and testing only**.

In production:
- RBAC filters should come from the backend after authentication
- Use JWT tokens with signed RBAC claims
- Never let clients specify their own hierarchy level or permissions
- Implement proper session management

The current Base64 encoding is for convenience in development. Production should use:
```python
# Production: JWT signing
import jwt
rbac_token = jwt.encode(rbac_filters, JWT_SECRET, algorithm='HS256')
```
