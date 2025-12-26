"""
Generate Postman Collection from FastAPI app.

This script generates a Postman collection with RBAC headers pre-configured
for testing the MaxiKash API with different user roles and hierarchy levels.
"""
import json
import base64
import inspect
from pathlib import Path
from app.main import app


def generate_postman_collection():
    """Generate Postman collection from FastAPI OpenAPI schema."""

    # Get OpenAPI schema
    openapi_schema = app.openapi()

    # Create Postman collection structure
    collection = {
        "info": {
            "name": openapi_schema.get("info", {}).get("title", "API Collection"),
            "description": openapi_schema.get("info", {}).get("description", ""),
            "version": openapi_schema.get("info", {}).get("version", "1.0.0"),
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
        },
        "item": []
    }

    # Get base URL from servers
    servers = openapi_schema.get("servers", [{"url": "http://localhost:8000"}])
    base_url = servers[0].get("url", "http://localhost:8000")

    # Group requests by tags
    tag_groups = {}

    # Process each path and method
    paths = openapi_schema.get("paths", {})
    for path, methods in paths.items():
        for method, details in methods.items():
            if method.lower() not in ["get", "post", "put", "patch", "delete", "options", "head"]:
                continue

            tags = details.get("tags", ["Default"])
            tag = tags[0] if tags else "Default"

            # Create request item
            request_item = {
                "name": details.get("summary", path),
                "request": {
                    "method": method.upper(),
                    "header": [],
                    "url": {
                        "raw": f"{{{{base_url}}}}{path}",
                        "host": ["{{base_url}}"],
                        "path": path.strip("/").split("/"),
                        "query": []
                    }
                },
                "event": []
            }

            # Add X-RBAC-Filters header for protected endpoints
            # Exclude health and root endpoints
            is_protected = path not in ["/health", "/"]
            if is_protected:
                request_item["request"]["header"].append({
                    "key": "X-RBAC-Filters",
                    "value": "{{rbac_filters}}",
                    "description": "Base64-encoded RBAC filters with user context (username, hierarchy_level, etc.)"
                })

            # Add description if available
            description_parts = []

            if "description" in details:
                description_parts.append(details["description"])

            if "summary" in details and details["summary"] != details.get("description", ""):
                description_parts.append(f"**Summary:** {details['summary']}")

            # Try to get the docstring from the actual function
            operation_id = details.get("operationId", "")
            if operation_id:
                try:
                    # Get the route function from the app
                    for route in app.routes:
                        if hasattr(route, 'endpoint') and hasattr(route.endpoint, '__name__'):
                            if route.endpoint.__name__ == operation_id or operation_id.endswith(route.endpoint.__name__):
                                docstring = inspect.getdoc(route.endpoint)
                                if docstring and docstring not in description_parts:
                                    description_parts.append(f"\n**Function Documentation:**\n```\n{docstring}\n```")
                                break
                except Exception:
                    pass

            # Add request body schema description if available
            if "requestBody" in details:
                request_desc = details["requestBody"].get("description", "")
                if request_desc:
                    description_parts.append(f"\n**Request Body:** {request_desc}")

            # Add response descriptions
            responses = details.get("responses", {})
            if responses:
                response_descriptions = []
                for status_code, response_info in responses.items():
                    resp_desc = response_info.get("description", "")
                    if resp_desc:
                        response_descriptions.append(f"- **{status_code}:** {resp_desc}")

                if response_descriptions:
                    description_parts.append("\n**Responses:**\n" + "\n".join(response_descriptions))

            if description_parts:
                request_item["request"]["description"] = "\n\n".join(description_parts)

            # Add parameters (query, path, header)
            parameters = details.get("parameters", [])
            for param in parameters:
                param_in = param.get("in", "")
                param_name = param.get("name", "")
                param_schema = param.get("schema", {})
                param_required = param.get("required", False)
                param_description = param.get("description", "")

                if param_in == "query":
                    # Add query parameters with detailed description
                    example_value = get_example_from_schema(param_schema, {}, param_name)

                    # Build detailed parameter description
                    param_desc_parts = []
                    if param_description:
                        param_desc_parts.append(param_description)

                    # Add type information
                    param_type = param_schema.get("type", "string")
                    param_desc_parts.append(f"Type: {param_type}")

                    # Add constraints
                    if "minimum" in param_schema:
                        param_desc_parts.append(f"Min: {param_schema['minimum']}")
                    if "maximum" in param_schema:
                        param_desc_parts.append(f"Max: {param_schema['maximum']}")
                    if "minLength" in param_schema:
                        param_desc_parts.append(f"Min length: {param_schema['minLength']}")
                    if "maxLength" in param_schema:
                        param_desc_parts.append(f"Max length: {param_schema['maxLength']}")
                    if "pattern" in param_schema:
                        param_desc_parts.append(f"Pattern: {param_schema['pattern']}")
                    if "enum" in param_schema:
                        param_desc_parts.append(f"Allowed values: {', '.join(map(str, param_schema['enum']))}")

                    # Add default value if exists
                    if "default" in param_schema:
                        param_desc_parts.append(f"Default: {param_schema['default']}")

                    full_description = " | ".join(param_desc_parts)

                    request_item["request"]["url"]["query"].append({
                        "key": param_name,
                        "value": str(example_value),
                        "description": full_description,
                        "disabled": not param_required
                    })
                elif param_in == "path":
                    # Path parameters are already in the URL, just update the raw URL
                    example_value = get_example_from_schema(param_schema)
                    # Replace {param} with example value in raw URL
                    request_item["request"]["url"]["raw"] = request_item["request"]["url"]["raw"].replace(
                        f"{{{param_name}}}",
                        str(example_value)
                    )
                elif param_in == "header":
                    # Add header parameters
                    example_value = get_example_from_schema(param_schema)
                    request_item["request"]["header"].append({
                        "key": param_name,
                        "value": str(example_value),
                        "description": param_description
                    })

            # Add request body if present
            if "requestBody" in details:
                content = details["requestBody"].get("content", {})
                if "application/json" in content:
                    schema = content["application/json"].get("schema", {})
                    request_item["request"]["header"].append({
                        "key": "Content-Type",
                        "value": "application/json"
                    })

                    # Get components schemas for better examples
                    components = openapi_schema.get("components", {})
                    schemas = components.get("schemas", {})

                    example_body = get_example_from_schema(schema, schemas)

                    # No special modifications needed for this API

                    # Generate body field documentation
                    body_docs = generate_body_documentation(schema, schemas)
                    if body_docs:
                        # Add body field documentation to description
                        if description_parts:
                            description_parts.append("\n**Request Body Fields:**\n" + body_docs)
                        else:
                            description_parts = ["\n**Request Body Fields:**\n" + body_docs]

                        # Update description with body docs
                        request_item["request"]["description"] = "\n\n".join(description_parts)

                    request_item["request"]["body"] = {
                        "mode": "raw",
                        "raw": json.dumps(example_body, indent=2),
                        "options": {
                            "raw": {
                                "language": "json"
                            }
                        }
                    }

            # Add test scripts for specific endpoints

            # RBAC Context endpoint: Convert data to base64 and save as environment variable
            if path == "/api/v1/rbac/context/{username}":
                test_script = """
// Parse response
let jsonData = pm.response.json();

// Get data field from successful response
if (jsonData.status === "success" && jsonData.data) {
    // Convert data object to JSON string
    let dataStr = JSON.stringify(jsonData.data);

    // Convert to base64
    let base64Data = btoa(dataStr);

    // Save to environment variable
    pm.environment.set("rbac_filters", base64Data);

    console.log("✓ RBAC filters updated from live data");
    console.log("Username:", jsonData.data.username);
    console.log("Hierarchy Level:", jsonData.data.hierarchy_level);
    console.log("Data Scope:", jsonData.data.data_scope);
    console.log("Base64:", base64Data);
} else {
    console.log("⚠ Response did not contain valid RBAC data");
}
""".strip()

                request_item["event"].append({
                    "listen": "test",
                    "script": {
                        "type": "text/javascript",
                        "exec": test_script.split("\n")
                    }
                })

            # Remove event array if empty
            if not request_item["event"]:
                del request_item["event"]

            # Add to tag group
            if tag not in tag_groups:
                tag_groups[tag] = {
                    "name": tag,
                    "item": []
                }
            tag_groups[tag]["item"].append(request_item)

    # Add tag groups to collection
    collection["item"] = list(tag_groups.values())

    # Add variables with RBAC filter presets
    collection["variable"] = [
        {
            "key": "base_url",
            "value": base_url,
            "type": "string"
        },
        {
            "key": "rbac_filters",
            "value": create_rbac_filter("juan.perez", 8, "personal_clients"),
            "type": "string",
            "description": "Default: Level 8 Promoter (personal data only)"
        },
        {
            "key": "rbac_filters_director",
            "value": create_rbac_filter("director", 1, "all_data"),
            "type": "string",
            "description": "Level 1 Director (full access)"
        },
        {
            "key": "rbac_filters_regional",
            "value": create_rbac_filter("regional.manager", 4, "regional_data"),
            "type": "string",
            "description": "Level 4 Regional Manager"
        },
        {
            "key": "rbac_filters_supervisor",
            "value": create_rbac_filter("supervisor", 6, "team_data"),
            "type": "string",
            "description": "Level 6 Supervisor"
        }
    ]

    return collection


def create_rbac_filter(username: str, hierarchy_level: int, data_scope: str) -> str:
    """Create Base64-encoded RBAC filter for Postman."""
    rbac_data = {
        "username": username,
        "hierarchy_level": hierarchy_level,
        "data_scope": data_scope,
        "geographic_scope": "single_branch",
        "role_ids": [4]  # Default promoter role
    }
    json_str = json.dumps(rbac_data)
    encoded = base64.b64encode(json_str.encode()).decode()
    return encoded


def generate_body_documentation(schema, all_schemas, indent=0):
    """Generate documentation for request body fields."""
    docs = []
    indent_str = "  " * indent

    # Handle $ref
    if "$ref" in schema:
        ref_path = schema["$ref"]
        if ref_path.startswith("#/components/schemas/"):
            schema_name = ref_path.split("/")[-1]
            if schema_name in all_schemas:
                return generate_body_documentation(all_schemas[schema_name], all_schemas, indent)
        return ""

    # Handle allOf
    if "allOf" in schema:
        for sub_schema in schema["allOf"]:
            sub_docs = generate_body_documentation(sub_schema, all_schemas, indent)
            if sub_docs:
                docs.append(sub_docs)
        return "\n".join(docs)

    # Document object properties
    if schema.get("type") == "object" or "properties" in schema:
        properties = schema.get("properties", {})
        required = schema.get("required", [])

        for prop_name, prop_schema in properties.items():
            # Build field documentation
            field_parts = [f"{indent_str}- **{prop_name}**"]

            # Add required indicator
            if prop_name in required:
                field_parts.append("(required)")

            # Add type
            prop_type = prop_schema.get("type", "object")
            prop_format = prop_schema.get("format", "")
            if prop_format:
                field_parts.append(f": `{prop_type}({prop_format})`")
            else:
                field_parts.append(f": `{prop_type}`")

            # Add description
            description = prop_schema.get("description", "")
            if description:
                field_parts.append(f"- {description}")

            # Add constraints
            constraints = []
            if "minimum" in prop_schema:
                constraints.append(f"min: {prop_schema['minimum']}")
            if "maximum" in prop_schema:
                constraints.append(f"max: {prop_schema['maximum']}")
            if "minLength" in prop_schema:
                constraints.append(f"min length: {prop_schema['minLength']}")
            if "maxLength" in prop_schema:
                constraints.append(f"max length: {prop_schema['maxLength']}")
            if "pattern" in prop_schema:
                constraints.append(f"pattern: `{prop_schema['pattern']}`")
            if "enum" in prop_schema:
                constraints.append(f"values: {', '.join(map(str, prop_schema['enum']))}")

            if constraints:
                field_parts.append(f" ({', '.join(constraints)})")

            # Add examples if available
            if "examples" in prop_schema and prop_schema["examples"]:
                example = prop_schema["examples"][0]
                field_parts.append(f" Example: `{example}`")
            elif "example" in prop_schema:
                field_parts.append(f" Example: `{prop_schema['example']}`")

            docs.append(" ".join(field_parts))

            # Document nested objects
            if prop_schema.get("type") == "object" and "properties" in prop_schema:
                nested_docs = generate_body_documentation(prop_schema, all_schemas, indent + 1)
                if nested_docs:
                    docs.append(nested_docs)

            # Document array items
            elif prop_schema.get("type") == "array" and "items" in prop_schema:
                items_schema = prop_schema["items"]
                if items_schema.get("type") == "object" or "$ref" in items_schema:
                    docs.append(f"{indent_str}  Array items:")
                    nested_docs = generate_body_documentation(items_schema, all_schemas, indent + 2)
                    if nested_docs:
                        docs.append(nested_docs)

    return "\n".join(docs)


def get_example_from_schema(schema, all_schemas=None, property_name=None):
    """Generate example data from JSON schema."""
    if all_schemas is None:
        all_schemas = {}

    # Check for explicit example
    if "example" in schema:
        return schema["example"]

    # Check for examples array
    if "examples" in schema and schema["examples"]:
        return schema["examples"][0]

    # Check for json_schema_extra examples (Pydantic v2)
    if "json_schema_extra" in schema and isinstance(schema["json_schema_extra"], dict):
        examples = schema["json_schema_extra"].get("examples", [])
        if examples:
            return examples[0]

    # Handle $ref
    if "$ref" in schema:
        ref_path = schema["$ref"]
        # Extract schema name from ref (e.g., "#/components/schemas/User" -> "User")
        if ref_path.startswith("#/components/schemas/"):
            schema_name = ref_path.split("/")[-1]
            if schema_name in all_schemas:
                return get_example_from_schema(all_schemas[schema_name], all_schemas)
        return {}

    # Handle anyOf, oneOf, allOf
    if "anyOf" in schema:
        return get_example_from_schema(schema["anyOf"][0], all_schemas)
    if "oneOf" in schema:
        return get_example_from_schema(schema["oneOf"][0], all_schemas)
    if "allOf" in schema:
        # Merge all schemas
        merged = {}
        for sub_schema in schema["allOf"]:
            example = get_example_from_schema(sub_schema, all_schemas)
            if isinstance(example, dict):
                merged.update(example)
        return merged

    schema_type = schema.get("type", "object")
    schema_format = schema.get("format", "")

    if schema_type == "object":
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        example = {}

        for prop_name, prop_schema in properties.items():
            # Include required fields and some optional ones
            if prop_name in required or len(example) < 5:
                example[prop_name] = get_example_from_schema(prop_schema, all_schemas, prop_name)

        return example if example else {}

    elif schema_type == "array":
        items = schema.get("items", {})
        min_items = schema.get("minItems", 1)
        return [get_example_from_schema(items, all_schemas, property_name) for _ in range(min_items)]

    elif schema_type == "string":
        # Handle string formats
        if schema_format == "email":
            return "user@example.com"
        elif schema_format == "date":
            return "2024-01-01"
        elif schema_format == "date-time":
            return "2024-01-01T00:00:00Z"
        elif schema_format == "uuid":
            return "123e4567-e89b-12d3-a456-426614174000"
        elif schema_format == "uri":
            return "https://example.com"
        elif schema_format == "password":
            return "********"
        elif "enum" in schema:
            return schema["enum"][0]
        else:
            default = schema.get("default", "string")
            return default

    elif schema_type == "integer":
        if "enum" in schema:
            return schema["enum"][0]
        minimum = schema.get("minimum", 0)
        maximum = schema.get("maximum", 100)
        default = schema.get("default", minimum)
        return default

    elif schema_type == "number":
        if "enum" in schema:
            return schema["enum"][0]
        minimum = schema.get("minimum", 0.0)
        default = schema.get("default", minimum)
        return default

    elif schema_type == "boolean":
        default = schema.get("default", True)
        return default

    elif schema_type == "null":
        return None

    else:
        return None


if __name__ == "__main__":
    collection = generate_postman_collection()

    # Create postman directory if it doesn't exist
    postman_dir = Path("postman")
    postman_dir.mkdir(exist_ok=True)

    output_file = postman_dir / "collection.json"
    with open(output_file, "w") as f:
        json.dump(collection, f, indent=2)

    print(f"✓ Postman collection generated successfully: {output_file}")
