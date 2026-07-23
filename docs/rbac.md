# Role-based access control

| Capability | Viewer | Annotator | Reviewer | Manager | Admin | Owner |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| View projects, datasets, documents | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Search extracted content | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Upload and process documents |  | ✓ | ✓ | ✓ | ✓ | ✓ |
| Save assigned annotations |  | ✓ | ✓ | ✓ | ✓ | ✓ |
| Review submitted annotations |  |  | ✓ | ✓ | ✓ | ✓ |
| Create projects/datasets/assignments |  |  |  | ✓ | ✓ | ✓ |
| Retry failed jobs |  |  |  | ✓ | ✓ | ✓ |
| Manage membership roles |  |  |  |  | ✓ | ✓ |
| Transfer ownership / destructive policy |  |  |  |  |  | ✓ |

The implementation uses a monotonic role weight for simple minimum-role checks. Sensitive operations can also use explicit role sets when the hierarchy is not sufficient.
