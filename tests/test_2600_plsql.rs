// -----------------------------------------------------------------------------
// Copyright (c) 2026 ADBC Drivers Contributors
//
// This software is dual-licensed to you under the Universal Permissive License
// (UPL) 1.0 as shown at https://oss.oracle.com/licenses/upl and Apache License
// 2.0 as shown at http://www.apache.org/licenses/LICENSE-2.0. You may choose
// either license.
//
// If you elect to accept the software under the Apache License, Version 2.0,
// the following applies:
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//    https://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.
// -----------------------------------------------------------------------------

mod common;

use std::sync::Arc;

use adbc_core::{Connection, Statement};
use arrow_array::{ArrayRef, Int32Array, RecordBatch};

use common::new_connection;

/// Verifies execute_update accepts PL/SQL with and without Arrow bind values.
#[test]
fn test_2600_plsql_execute_update() {
    let Some(mut connection) = new_connection() else {
        return;
    };

    let mut statement = connection.new_statement().expect("create statement");
    statement
        .set_sql_query("BEGIN NULL; END;")
        .expect("set PL/SQL block");
    statement
        .execute_update()
        .expect("execute PL/SQL block without binds");

    let mut statement = connection.new_statement().expect("create statement");
    statement
        .set_sql_query("BEGIN IF :1 = 1 THEN NULL; END IF; END;")
        .expect("set bound PL/SQL block");
    statement
        .bind(
            RecordBatch::try_from_iter(vec![(
                "value",
                Arc::new(Int32Array::from(vec![1])) as ArrayRef,
            )])
            .expect("create bind batch"),
        )
        .expect("bind PL/SQL parameter");
    statement
        .execute_update()
        .expect("execute PL/SQL block with binds");
}
