# 合成记录

<!-- NOVEL_WORKSHOP_LEARNING_START -->
```json
{
  "data": {
    "chapter_confirmations": {
      "ch 02": {
        "archived": true,
        "chapter_id": "ch 02",
        "events_count": 15,
        "history_path": "learning-history/ch_02.json",
        "project_id": "syn-r562",
        "sha256": "3d716c0c2bce6efe45adf6d6f39368314b1dd702ac7c0fdade9fe0b44397fec2",
        "summary": {
          "artifact_sha256": null,
          "chapter_id": "ch 02",
          "chapter_status": "final_confirmation_recorded",
          "current_stage": null,
          "last_valid_confirmation": {
            "artifact_sha256": "864121fb138fb5927b15edae3a9cec1e42d10853405129f66866948a93a288b6",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "定稿。",
              "decision": "accept_final_version",
              "event_id": "c2-c-final",
              "mode": "human",
              "source_ref": "合成确认#2-final"
            },
            "presentation_id": "c2-p-final",
            "presentation_version": "ddb3856f5da412120fdcda0c07f6c95f1012f748fc08e579cd9d9025f1b64b4b",
            "stage": "final"
          },
          "next_action": "record_existing_author_gate",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "final_confirmation_recorded",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c2-p-draft",
              "draft_presentation_version": "ac3ea94832e5165f9273b2d1cc5eef12e28835cca05ee64b8d7eb5482052dd37",
              "draft_sha256": "ae416654e026df410b8dbf3093c02504f05d5f58f6699075f23c72a0467b807d",
              "returned_sha256": "5aa41b96096fb24fb9b3d4b40cc4ee0f5a9cb9bb64f3731c45f0930482395719",
              "teacher_return_id": "c2-return"
            }
          ],
          "workflow_policy": {
            "author_quote": "合成：这本不看图，初稿交教师。",
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "source_ref": "合成消息#1",
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        }
      },
      "ch01": {
        "archived": true,
        "chapter_id": "ch01",
        "events_count": 15,
        "history_path": "learning-history/ch01.json",
        "project_id": "syn-r562",
        "sha256": "99a6225fb0a2ac27f6e2f087ba38126dbbf6a0e510a729084bc39bd3f942a820",
        "summary": {
          "artifact_sha256": null,
          "chapter_id": "ch01",
          "chapter_status": "final_confirmation_recorded",
          "current_stage": null,
          "last_valid_confirmation": {
            "artifact_sha256": "07dff4affca3024e56251500a26bf484451415075b0b0ab2b8ab79c3b599baa8",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "定稿。",
              "decision": "accept_final_version",
              "event_id": "c1-c-final",
              "mode": "human",
              "source_ref": "合成确认#1-final"
            },
            "presentation_id": "c1-p-final",
            "presentation_version": "dbe87811a7ac37f4044a8f97930f345a83fa13cc4227ccf386ee15d30ee70ad8",
            "stage": "final"
          },
          "next_action": "record_existing_author_gate",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "final_confirmation_recorded",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c1-p-draft",
              "draft_presentation_version": "e119d0fa7ceba2d90ff649516dd1b3701cbc3247355a169c882075fb538c95e3",
              "draft_sha256": "27044656d27d7edfe0b8114473362d4f99e22f414ec0b4f106aafa838539821a",
              "returned_sha256": "a8c4470ab8f9bf14f01f2b7f0e29b07899b41e95f79987cd38b066c0850b5fdf",
              "teacher_return_id": "c1-return"
            }
          ],
          "workflow_policy": {
            "author_quote": "合成：这本不看图，初稿交教师。",
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "source_ref": "合成消息#1",
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        }
      },
      "ch03": {
        "chapter_id": "ch03",
        "history": [
          {
            "action": "present",
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：scope可以。",
              "event_id": "c3-c-scope",
              "mode": "human",
              "source_ref": "合成确认#3-scope"
            },
            "content": "合成：第3章scope阶段的展示。",
            "dependencies": [],
            "presentation_id": "c3-p-scope",
            "source_ref": "合成展示#3-scope",
            "stage": "scope",
            "status": "confirmed",
            "version": "ded87665dd3fa153d67d6089a74e2774c17598cef0d737924a5555df5bf82f9b"
          },
          {
            "action": "present",
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：outline可以。",
              "event_id": "c3-c-outline",
              "mode": "human",
              "source_ref": "合成确认#3-outline"
            },
            "content": "合成：第3章outline阶段的展示。",
            "dependencies": [
              {
                "confirmation_event_id": "c3-c-scope",
                "presentation_id": "c3-p-scope",
                "stage": "scope",
                "version": "ded87665dd3fa153d67d6089a74e2774c17598cef0d737924a5555df5bf82f9b"
              }
            ],
            "presentation_id": "c3-p-outline",
            "source_ref": "合成展示#3-outline",
            "stage": "outline",
            "status": "confirmed",
            "version": "6475cdef048b45f754d1dabdd2df967de355ac4ad578cb24e11fef2530d0fdb5"
          },
          {
            "action": "present",
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：preparation可以。",
              "event_id": "c3-c-preparation",
              "mode": "human",
              "source_ref": "合成确认#3-preparation"
            },
            "content": "合成：第3章preparation阶段的展示。",
            "dependencies": [
              {
                "confirmation_event_id": "c3-c-scope",
                "presentation_id": "c3-p-scope",
                "stage": "scope",
                "version": "ded87665dd3fa153d67d6089a74e2774c17598cef0d737924a5555df5bf82f9b"
              },
              {
                "confirmation_event_id": "c3-c-outline",
                "presentation_id": "c3-p-outline",
                "stage": "outline",
                "version": "6475cdef048b45f754d1dabdd2df967de355ac4ad578cb24e11fef2530d0fdb5"
              }
            ],
            "presentation_id": "c3-p-preparation",
            "source_ref": "合成展示#3-preparation",
            "stage": "preparation",
            "status": "confirmed",
            "version": "c108b7374676676220ac3e6160eca290d682d1d832fc1232a2b9ee80540a761e"
          },
          {
            "action": "present",
            "artifact_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：draft可以。",
              "event_id": "c3-c-draft",
              "mode": "human",
              "source_ref": "合成确认#3-draft"
            },
            "content": "[blob:sha256:62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e chars:500 path:learning-blobs/62af82c18fbc38b5.txt]",
            "dependencies": [
              {
                "confirmation_event_id": "c3-c-scope",
                "presentation_id": "c3-p-scope",
                "stage": "scope",
                "version": "ded87665dd3fa153d67d6089a74e2774c17598cef0d737924a5555df5bf82f9b"
              },
              {
                "confirmation_event_id": "c3-c-outline",
                "presentation_id": "c3-p-outline",
                "stage": "outline",
                "version": "6475cdef048b45f754d1dabdd2df967de355ac4ad578cb24e11fef2530d0fdb5"
              },
              {
                "confirmation_event_id": "c3-c-preparation",
                "presentation_id": "c3-p-preparation",
                "stage": "preparation",
                "version": "c108b7374676676220ac3e6160eca290d682d1d832fc1232a2b9ee80540a761e"
              }
            ],
            "presentation_id": "c3-p-draft",
            "source_ref": "合成展示#3-draft",
            "stage": "draft",
            "status": "confirmed",
            "version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a"
          },
          {
            "action": "present",
            "artifact_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：review可以。",
              "event_id": "c3-c-review",
              "mode": "human",
              "source_ref": "合成确认#3-review"
            },
            "content": "合成：第3章review阶段的展示。",
            "dependencies": [
              {
                "confirmation_event_id": "c3-c-scope",
                "presentation_id": "c3-p-scope",
                "stage": "scope",
                "version": "ded87665dd3fa153d67d6089a74e2774c17598cef0d737924a5555df5bf82f9b"
              },
              {
                "confirmation_event_id": "c3-c-outline",
                "presentation_id": "c3-p-outline",
                "stage": "outline",
                "version": "6475cdef048b45f754d1dabdd2df967de355ac4ad578cb24e11fef2530d0fdb5"
              },
              {
                "confirmation_event_id": "c3-c-preparation",
                "presentation_id": "c3-p-preparation",
                "stage": "preparation",
                "version": "c108b7374676676220ac3e6160eca290d682d1d832fc1232a2b9ee80540a761e"
              },
              {
                "confirmation_event_id": "c3-c-draft",
                "presentation_id": "c3-p-draft",
                "stage": "draft",
                "version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a"
              }
            ],
            "presentation_id": "c3-p-review",
            "returned_sha256": "e01cc958cee3e26b39879999d7e2677503e56d5dbb5b0baff2b451c9a48f40ed",
            "source_ref": "合成展示#3-review",
            "stage": "review",
            "status": "confirmed",
            "teacher_return_id": "c3-return",
            "version": "99d462500b151f23de27a6e3a59d475deaac36b040fe94bfe0ed7df6a30554ef"
          },
          {
            "action": "present",
            "artifact_sha256": "ef7eadfb474b3fbf3a18c1d7091ce0a14e99118fe4ab4b9d54412019d2fbb97d",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：revision可以。",
              "event_id": "c3-c-revision",
              "mode": "human",
              "source_ref": "合成确认#3-revision"
            },
            "content": "[blob:sha256:ef7eadfb474b3fbf3a18c1d7091ce0a14e99118fe4ab4b9d54412019d2fbb97d chars:580 path:learning-blobs/ef7eadfb474b3fbf.txt]",
            "dependencies": [
              {
                "confirmation_event_id": "c3-c-scope",
                "presentation_id": "c3-p-scope",
                "stage": "scope",
                "version": "ded87665dd3fa153d67d6089a74e2774c17598cef0d737924a5555df5bf82f9b"
              },
              {
                "confirmation_event_id": "c3-c-outline",
                "presentation_id": "c3-p-outline",
                "stage": "outline",
                "version": "6475cdef048b45f754d1dabdd2df967de355ac4ad578cb24e11fef2530d0fdb5"
              },
              {
                "confirmation_event_id": "c3-c-preparation",
                "presentation_id": "c3-p-preparation",
                "stage": "preparation",
                "version": "c108b7374676676220ac3e6160eca290d682d1d832fc1232a2b9ee80540a761e"
              },
              {
                "confirmation_event_id": "c3-c-draft",
                "presentation_id": "c3-p-draft",
                "stage": "draft",
                "version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a"
              },
              {
                "confirmation_event_id": "c3-c-review",
                "presentation_id": "c3-p-review",
                "stage": "review",
                "version": "99d462500b151f23de27a6e3a59d475deaac36b040fe94bfe0ed7df6a30554ef"
              }
            ],
            "presentation_id": "c3-p-revision",
            "source_ref": "合成展示#3-revision",
            "stage": "revision",
            "status": "confirmed",
            "version": "de9666d721bc27b7129c79a980d251ddeb104e3c6b1a1f4d71f2c2dbba8042e6"
          },
          {
            "action": "present",
            "artifact_sha256": "ef7eadfb474b3fbf3a18c1d7091ce0a14e99118fe4ab4b9d54412019d2fbb97d",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "定稿。",
              "decision": "accept_final_version",
              "event_id": "c3-c-final",
              "mode": "human",
              "source_ref": "合成确认#3-final"
            },
            "content": "[blob:sha256:ef7eadfb474b3fbf3a18c1d7091ce0a14e99118fe4ab4b9d54412019d2fbb97d chars:580 path:learning-blobs/ef7eadfb474b3fbf.txt]",
            "dependencies": [
              {
                "confirmation_event_id": "c3-c-scope",
                "presentation_id": "c3-p-scope",
                "stage": "scope",
                "version": "ded87665dd3fa153d67d6089a74e2774c17598cef0d737924a5555df5bf82f9b"
              },
              {
                "confirmation_event_id": "c3-c-outline",
                "presentation_id": "c3-p-outline",
                "stage": "outline",
                "version": "6475cdef048b45f754d1dabdd2df967de355ac4ad578cb24e11fef2530d0fdb5"
              },
              {
                "confirmation_event_id": "c3-c-preparation",
                "presentation_id": "c3-p-preparation",
                "stage": "preparation",
                "version": "c108b7374676676220ac3e6160eca290d682d1d832fc1232a2b9ee80540a761e"
              },
              {
                "confirmation_event_id": "c3-c-draft",
                "presentation_id": "c3-p-draft",
                "stage": "draft",
                "version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a"
              },
              {
                "confirmation_event_id": "c3-c-review",
                "presentation_id": "c3-p-review",
                "stage": "review",
                "version": "99d462500b151f23de27a6e3a59d475deaac36b040fe94bfe0ed7df6a30554ef"
              },
              {
                "confirmation_event_id": "c3-c-revision",
                "presentation_id": "c3-p-revision",
                "stage": "revision",
                "version": "de9666d721bc27b7129c79a980d251ddeb104e3c6b1a1f4d71f2c2dbba8042e6"
              }
            ],
            "presentation_id": "c3-p-final",
            "source_ref": "合成展示#3-final",
            "stage": "final",
            "status": "confirmed",
            "version": "86c86fdecc7b61de0703ab44d1652ec960ff5e168abe5a411fb15523f7e8f5ca"
          }
        ],
        "project_id": "syn-r562",
        "teacher_returns": [
          {
            "chapter_id": "ch03",
            "draft_presentation_id": "c3-p-draft",
            "draft_presentation_version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a",
            "draft_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
            "event_id": "c3-return",
            "project_id": "syn-r562",
            "returned_sha256": "e01cc958cee3e26b39879999d7e2677503e56d5dbb5b0baff2b451c9a48f40ed",
            "returned_text": "[blob:sha256:e01cc958cee3e26b39879999d7e2677503e56d5dbb5b0baff2b451c9a48f40ed chars:560 path:learning-blobs/e01cc958cee3e26b.txt]",
            "source_ref": "合成回传#3",
            "teacher_name": "合成教师"
          }
        ],
        "workflow_policy": {
          "actor_role": "author",
          "author_quote": "合成：这本不看图，初稿交教师。",
          "event_id": "cfg",
          "mode": "human",
          "source_ref": "合成消息#1",
          "teacher_handoff": "user_return",
          "visual_required": false
        }
      }
    },
    "chapter_workflow_policy": {
      "actor_role": "author",
      "author_quote": "合成：这本不看图，初稿交教师。",
      "event_id": "cfg",
      "mode": "human",
      "source_ref": "合成消息#1",
      "teacher_handoff": "user_return",
      "visual_required": false
    },
    "demonstration_learning": {
      "enabled": false,
      "loop_enabled": false
    },
    "demonstrations": {},
    "learning_events": {
      "c1-c-draft": {
        "archived": true,
        "chapter_id": "ch01",
        "history_path": "learning-history/ch01.json",
        "op": "chapter_gate",
        "payload_sha256": "470d84bf38e778f392b900b57db2fb9df1a9f8dc7a74be9f7263e23e42863763",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch01",
          "chapter_status": "await_teacher_return",
          "current_stage": "review",
          "last_valid_confirmation": {
            "artifact_sha256": "27044656d27d7edfe0b8114473362d4f99e22f414ec0b4f106aafa838539821a",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：draft可以。",
              "event_id": "c1-c-draft",
              "mode": "human",
              "source_ref": "合成确认#1-draft"
            },
            "presentation_id": "c1-p-draft",
            "presentation_version": "e119d0fa7ceba2d90ff649516dd1b3701cbc3247355a169c882075fb538c95e3",
            "stage": "draft"
          },
          "next_action": "teacher_return",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "await_teacher_return",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c1-c-final": {
        "archived": true,
        "chapter_id": "ch01",
        "history_path": "learning-history/ch01.json",
        "op": "chapter_gate",
        "payload_sha256": "d11158a2437ea7ab4b4bcc429dc3ae25ca43221fe1b1e8dda6cf3ff630eb4891",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch01",
          "chapter_status": "final_confirmation_recorded",
          "current_stage": null,
          "last_valid_confirmation": {
            "artifact_sha256": "07dff4affca3024e56251500a26bf484451415075b0b0ab2b8ab79c3b599baa8",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "定稿。",
              "decision": "accept_final_version",
              "event_id": "c1-c-final",
              "mode": "human",
              "source_ref": "合成确认#1-final"
            },
            "presentation_id": "c1-p-final",
            "presentation_version": "dbe87811a7ac37f4044a8f97930f345a83fa13cc4227ccf386ee15d30ee70ad8",
            "stage": "final"
          },
          "next_action": "record_existing_author_gate",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "final_confirmation_recorded",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c1-p-draft",
              "draft_presentation_version": "e119d0fa7ceba2d90ff649516dd1b3701cbc3247355a169c882075fb538c95e3",
              "draft_sha256": "27044656d27d7edfe0b8114473362d4f99e22f414ec0b4f106aafa838539821a",
              "returned_sha256": "a8c4470ab8f9bf14f01f2b7f0e29b07899b41e95f79987cd38b066c0850b5fdf",
              "teacher_return_id": "c1-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c1-c-outline": {
        "archived": true,
        "chapter_id": "ch01",
        "history_path": "learning-history/ch01.json",
        "op": "chapter_gate",
        "payload_sha256": "b26a32c166350c7fe222b5c549c8c7674af6369f149293ef3b1d69a8a6b98020",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch01",
          "chapter_status": "awaiting_presentation",
          "current_stage": "preparation",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：outline可以。",
              "event_id": "c1-c-outline",
              "mode": "human",
              "source_ref": "合成确认#1-outline"
            },
            "presentation_id": "c1-p-outline",
            "presentation_version": "ae20d36dc98c4d197591cd0a4a956c7adf88774dd57921acee5295707be6309b",
            "stage": "outline"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "awaiting_presentation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c1-c-preparation": {
        "archived": true,
        "chapter_id": "ch01",
        "history_path": "learning-history/ch01.json",
        "op": "chapter_gate",
        "payload_sha256": "661de097a24bf65a9e83b2f2fb4b2c1bdf93d010015f510a191f2272ff1b2863",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch01",
          "chapter_status": "awaiting_presentation",
          "current_stage": "draft",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：preparation可以。",
              "event_id": "c1-c-preparation",
              "mode": "human",
              "source_ref": "合成确认#1-preparation"
            },
            "presentation_id": "c1-p-preparation",
            "presentation_version": "e4113b61ff52b756eebfd94126eb6b04cf1045c5105324596f9196c1712ab53c",
            "stage": "preparation"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "awaiting_presentation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c1-c-review": {
        "archived": true,
        "chapter_id": "ch01",
        "history_path": "learning-history/ch01.json",
        "op": "chapter_gate",
        "payload_sha256": "b672490e068eba4f6beba44805bdfe260c801cb23dcff73ff2a40257a86be4f6",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch01",
          "chapter_status": "awaiting_presentation",
          "current_stage": "revision",
          "last_valid_confirmation": {
            "artifact_sha256": "27044656d27d7edfe0b8114473362d4f99e22f414ec0b4f106aafa838539821a",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：review可以。",
              "event_id": "c1-c-review",
              "mode": "human",
              "source_ref": "合成确认#1-review"
            },
            "presentation_id": "c1-p-review",
            "presentation_version": "a2b017e3745dbd421fd2cf2315c507a553e11df6109d95f10c552d7cc5643870",
            "stage": "review"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "awaiting_presentation",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c1-p-draft",
              "draft_presentation_version": "e119d0fa7ceba2d90ff649516dd1b3701cbc3247355a169c882075fb538c95e3",
              "draft_sha256": "27044656d27d7edfe0b8114473362d4f99e22f414ec0b4f106aafa838539821a",
              "returned_sha256": "a8c4470ab8f9bf14f01f2b7f0e29b07899b41e95f79987cd38b066c0850b5fdf",
              "teacher_return_id": "c1-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c1-c-revision": {
        "archived": true,
        "chapter_id": "ch01",
        "history_path": "learning-history/ch01.json",
        "op": "chapter_gate",
        "payload_sha256": "b5b2884650cbbbfaff0b135833e25c8d595d1dfe7f03e2b515285eaf94dbe79b",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch01",
          "chapter_status": "awaiting_presentation",
          "current_stage": "final",
          "last_valid_confirmation": {
            "artifact_sha256": "07dff4affca3024e56251500a26bf484451415075b0b0ab2b8ab79c3b599baa8",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：revision可以。",
              "event_id": "c1-c-revision",
              "mode": "human",
              "source_ref": "合成确认#1-revision"
            },
            "presentation_id": "c1-p-revision",
            "presentation_version": "fe0011a9acc0c93edd4cefdd85a83e5eb4cc16fbb32af39e3d2b9424fa843156",
            "stage": "revision"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "awaiting_presentation",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c1-p-draft",
              "draft_presentation_version": "e119d0fa7ceba2d90ff649516dd1b3701cbc3247355a169c882075fb538c95e3",
              "draft_sha256": "27044656d27d7edfe0b8114473362d4f99e22f414ec0b4f106aafa838539821a",
              "returned_sha256": "a8c4470ab8f9bf14f01f2b7f0e29b07899b41e95f79987cd38b066c0850b5fdf",
              "teacher_return_id": "c1-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c1-c-scope": {
        "archived": true,
        "chapter_id": "ch01",
        "history_path": "learning-history/ch01.json",
        "op": "chapter_gate",
        "payload_sha256": "b8cfe3a6abcc7881ff36f45b2c950331f1fd9f95aee784a0dee6d8c0c5a6ba44",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch01",
          "chapter_status": "awaiting_presentation",
          "current_stage": "outline",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：scope可以。",
              "event_id": "c1-c-scope",
              "mode": "human",
              "source_ref": "合成确认#1-scope"
            },
            "presentation_id": "c1-p-scope",
            "presentation_version": "80931f2e9ade18bd9a7c8dfdd60fc14b9278d96b36385b613c0d9dfdd31a5cd8",
            "stage": "scope"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "awaiting_presentation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c1-p-draft": {
        "archived": true,
        "chapter_id": "ch01",
        "history_path": "learning-history/ch01.json",
        "op": "chapter_gate",
        "payload_sha256": "2bde12c67cffefa866356dffeb7fb919cb732a09c396364509c8878b8769c415",
        "result": {
          "artifact_sha256": "27044656d27d7edfe0b8114473362d4f99e22f414ec0b4f106aafa838539821a",
          "chapter_id": "ch01",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "draft",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：preparation可以。",
              "event_id": "c1-c-preparation",
              "mode": "human",
              "source_ref": "合成确认#1-preparation"
            },
            "presentation_id": "c1-p-preparation",
            "presentation_version": "e4113b61ff52b756eebfd94126eb6b04cf1045c5105324596f9196c1712ab53c",
            "stage": "preparation"
          },
          "next_action": "confirm",
          "presentation_id": "c1-p-draft",
          "presentation_version": "e119d0fa7ceba2d90ff649516dd1b3701cbc3247355a169c882075fb538c95e3",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c1-p-final": {
        "archived": true,
        "chapter_id": "ch01",
        "history_path": "learning-history/ch01.json",
        "op": "chapter_gate",
        "payload_sha256": "ef98d55137d80bb55a7290a1765b4f820469e0c682621f8ce09aa52392c8f3c4",
        "result": {
          "artifact_sha256": "07dff4affca3024e56251500a26bf484451415075b0b0ab2b8ab79c3b599baa8",
          "chapter_id": "ch01",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "final",
          "last_valid_confirmation": {
            "artifact_sha256": "07dff4affca3024e56251500a26bf484451415075b0b0ab2b8ab79c3b599baa8",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：revision可以。",
              "event_id": "c1-c-revision",
              "mode": "human",
              "source_ref": "合成确认#1-revision"
            },
            "presentation_id": "c1-p-revision",
            "presentation_version": "fe0011a9acc0c93edd4cefdd85a83e5eb4cc16fbb32af39e3d2b9424fa843156",
            "stage": "revision"
          },
          "next_action": "confirm",
          "presentation_id": "c1-p-final",
          "presentation_version": "dbe87811a7ac37f4044a8f97930f345a83fa13cc4227ccf386ee15d30ee70ad8",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c1-p-draft",
              "draft_presentation_version": "e119d0fa7ceba2d90ff649516dd1b3701cbc3247355a169c882075fb538c95e3",
              "draft_sha256": "27044656d27d7edfe0b8114473362d4f99e22f414ec0b4f106aafa838539821a",
              "returned_sha256": "a8c4470ab8f9bf14f01f2b7f0e29b07899b41e95f79987cd38b066c0850b5fdf",
              "teacher_return_id": "c1-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c1-p-outline": {
        "archived": true,
        "chapter_id": "ch01",
        "history_path": "learning-history/ch01.json",
        "op": "chapter_gate",
        "payload_sha256": "231c86ccd7a2082104e8fe38642a9d958c1695440f890471624b7122f374e18e",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch01",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "outline",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：scope可以。",
              "event_id": "c1-c-scope",
              "mode": "human",
              "source_ref": "合成确认#1-scope"
            },
            "presentation_id": "c1-p-scope",
            "presentation_version": "80931f2e9ade18bd9a7c8dfdd60fc14b9278d96b36385b613c0d9dfdd31a5cd8",
            "stage": "scope"
          },
          "next_action": "confirm",
          "presentation_id": "c1-p-outline",
          "presentation_version": "ae20d36dc98c4d197591cd0a4a956c7adf88774dd57921acee5295707be6309b",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c1-p-preparation": {
        "archived": true,
        "chapter_id": "ch01",
        "history_path": "learning-history/ch01.json",
        "op": "chapter_gate",
        "payload_sha256": "8adfc2ece294ccc85855685553385374205d58bc1902e1ab1d809f093a134cac",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch01",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "preparation",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：outline可以。",
              "event_id": "c1-c-outline",
              "mode": "human",
              "source_ref": "合成确认#1-outline"
            },
            "presentation_id": "c1-p-outline",
            "presentation_version": "ae20d36dc98c4d197591cd0a4a956c7adf88774dd57921acee5295707be6309b",
            "stage": "outline"
          },
          "next_action": "confirm",
          "presentation_id": "c1-p-preparation",
          "presentation_version": "e4113b61ff52b756eebfd94126eb6b04cf1045c5105324596f9196c1712ab53c",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c1-p-review": {
        "archived": true,
        "chapter_id": "ch01",
        "history_path": "learning-history/ch01.json",
        "op": "chapter_gate",
        "payload_sha256": "bae21be85d21f432795bfcd2927a4ddfdbb8cadd3363e8a8a1aedbcea4823c92",
        "result": {
          "artifact_sha256": "27044656d27d7edfe0b8114473362d4f99e22f414ec0b4f106aafa838539821a",
          "chapter_id": "ch01",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "review",
          "last_valid_confirmation": {
            "artifact_sha256": "27044656d27d7edfe0b8114473362d4f99e22f414ec0b4f106aafa838539821a",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：draft可以。",
              "event_id": "c1-c-draft",
              "mode": "human",
              "source_ref": "合成确认#1-draft"
            },
            "presentation_id": "c1-p-draft",
            "presentation_version": "e119d0fa7ceba2d90ff649516dd1b3701cbc3247355a169c882075fb538c95e3",
            "stage": "draft"
          },
          "next_action": "confirm",
          "presentation_id": "c1-p-review",
          "presentation_version": "a2b017e3745dbd421fd2cf2315c507a553e11df6109d95f10c552d7cc5643870",
          "project_id": "syn-r562",
          "returned_sha256": "a8c4470ab8f9bf14f01f2b7f0e29b07899b41e95f79987cd38b066c0850b5fdf",
          "status": "awaiting_confirmation",
          "teacher_return_id": "c1-return",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c1-p-draft",
              "draft_presentation_version": "e119d0fa7ceba2d90ff649516dd1b3701cbc3247355a169c882075fb538c95e3",
              "draft_sha256": "27044656d27d7edfe0b8114473362d4f99e22f414ec0b4f106aafa838539821a",
              "returned_sha256": "a8c4470ab8f9bf14f01f2b7f0e29b07899b41e95f79987cd38b066c0850b5fdf",
              "teacher_return_id": "c1-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c1-p-revision": {
        "archived": true,
        "chapter_id": "ch01",
        "history_path": "learning-history/ch01.json",
        "op": "chapter_gate",
        "payload_sha256": "7ac1f30cc1784a1bf287c75ddff9d8ff6cc53673d2fba5e0d7bb6b1a6a404790",
        "result": {
          "artifact_sha256": "07dff4affca3024e56251500a26bf484451415075b0b0ab2b8ab79c3b599baa8",
          "chapter_id": "ch01",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "revision",
          "last_valid_confirmation": {
            "artifact_sha256": "27044656d27d7edfe0b8114473362d4f99e22f414ec0b4f106aafa838539821a",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：review可以。",
              "event_id": "c1-c-review",
              "mode": "human",
              "source_ref": "合成确认#1-review"
            },
            "presentation_id": "c1-p-review",
            "presentation_version": "a2b017e3745dbd421fd2cf2315c507a553e11df6109d95f10c552d7cc5643870",
            "stage": "review"
          },
          "next_action": "confirm",
          "presentation_id": "c1-p-revision",
          "presentation_version": "fe0011a9acc0c93edd4cefdd85a83e5eb4cc16fbb32af39e3d2b9424fa843156",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c1-p-draft",
              "draft_presentation_version": "e119d0fa7ceba2d90ff649516dd1b3701cbc3247355a169c882075fb538c95e3",
              "draft_sha256": "27044656d27d7edfe0b8114473362d4f99e22f414ec0b4f106aafa838539821a",
              "returned_sha256": "a8c4470ab8f9bf14f01f2b7f0e29b07899b41e95f79987cd38b066c0850b5fdf",
              "teacher_return_id": "c1-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c1-p-scope": {
        "archived": true,
        "chapter_id": "ch01",
        "history_path": "learning-history/ch01.json",
        "op": "chapter_gate",
        "payload_sha256": "d7f5fddd3eb61536698538bb7071cfb95776b3f3950cd9ad0a856d367afa4f47",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch01",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "scope",
          "last_valid_confirmation": null,
          "next_action": "confirm",
          "presentation_id": "c1-p-scope",
          "presentation_version": "80931f2e9ade18bd9a7c8dfdd60fc14b9278d96b36385b613c0d9dfdd31a5cd8",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c1-return": {
        "archived": true,
        "chapter_id": "ch01",
        "history_path": "learning-history/ch01.json",
        "op": "chapter_gate",
        "payload_sha256": "ba7f93bf57289a960bbfddf9bd4694079f638777764f5a62270d73938d837f7e",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch01",
          "chapter_status": "awaiting_presentation",
          "current_stage": "review",
          "last_valid_confirmation": {
            "artifact_sha256": "27044656d27d7edfe0b8114473362d4f99e22f414ec0b4f106aafa838539821a",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：draft可以。",
              "event_id": "c1-c-draft",
              "mode": "human",
              "source_ref": "合成确认#1-draft"
            },
            "presentation_id": "c1-p-draft",
            "presentation_version": "e119d0fa7ceba2d90ff649516dd1b3701cbc3247355a169c882075fb538c95e3",
            "stage": "draft"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "returned_sha256": "a8c4470ab8f9bf14f01f2b7f0e29b07899b41e95f79987cd38b066c0850b5fdf",
          "status": "awaiting_presentation",
          "teacher_return_id": "c1-return",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c1-p-draft",
              "draft_presentation_version": "e119d0fa7ceba2d90ff649516dd1b3701cbc3247355a169c882075fb538c95e3",
              "draft_sha256": "27044656d27d7edfe0b8114473362d4f99e22f414ec0b4f106aafa838539821a",
              "returned_sha256": "a8c4470ab8f9bf14f01f2b7f0e29b07899b41e95f79987cd38b066c0850b5fdf",
              "teacher_return_id": "c1-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c2-c-draft": {
        "archived": true,
        "chapter_id": "ch 02",
        "history_path": "learning-history/ch_02.json",
        "op": "chapter_gate",
        "payload_sha256": "46b3973142024ea51836556b70edbcc11c687c25b3474dd58757dd80c200c3aa",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch 02",
          "chapter_status": "await_teacher_return",
          "current_stage": "review",
          "last_valid_confirmation": {
            "artifact_sha256": "ae416654e026df410b8dbf3093c02504f05d5f58f6699075f23c72a0467b807d",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：draft可以。",
              "event_id": "c2-c-draft",
              "mode": "human",
              "source_ref": "合成确认#2-draft"
            },
            "presentation_id": "c2-p-draft",
            "presentation_version": "ac3ea94832e5165f9273b2d1cc5eef12e28835cca05ee64b8d7eb5482052dd37",
            "stage": "draft"
          },
          "next_action": "teacher_return",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "await_teacher_return",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c2-c-final": {
        "archived": true,
        "chapter_id": "ch 02",
        "history_path": "learning-history/ch_02.json",
        "op": "chapter_gate",
        "payload_sha256": "eb9af63a3dd658c34393cc7da255f61392fffcc52c40a1f3f726f556d7f370b6",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch 02",
          "chapter_status": "final_confirmation_recorded",
          "current_stage": null,
          "last_valid_confirmation": {
            "artifact_sha256": "864121fb138fb5927b15edae3a9cec1e42d10853405129f66866948a93a288b6",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "定稿。",
              "decision": "accept_final_version",
              "event_id": "c2-c-final",
              "mode": "human",
              "source_ref": "合成确认#2-final"
            },
            "presentation_id": "c2-p-final",
            "presentation_version": "ddb3856f5da412120fdcda0c07f6c95f1012f748fc08e579cd9d9025f1b64b4b",
            "stage": "final"
          },
          "next_action": "record_existing_author_gate",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "final_confirmation_recorded",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c2-p-draft",
              "draft_presentation_version": "ac3ea94832e5165f9273b2d1cc5eef12e28835cca05ee64b8d7eb5482052dd37",
              "draft_sha256": "ae416654e026df410b8dbf3093c02504f05d5f58f6699075f23c72a0467b807d",
              "returned_sha256": "5aa41b96096fb24fb9b3d4b40cc4ee0f5a9cb9bb64f3731c45f0930482395719",
              "teacher_return_id": "c2-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c2-c-outline": {
        "archived": true,
        "chapter_id": "ch 02",
        "history_path": "learning-history/ch_02.json",
        "op": "chapter_gate",
        "payload_sha256": "01513660c26a80d466f3140746206cf62f112c436b2a8d945598cc25f1688362",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch 02",
          "chapter_status": "awaiting_presentation",
          "current_stage": "preparation",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：outline可以。",
              "event_id": "c2-c-outline",
              "mode": "human",
              "source_ref": "合成确认#2-outline"
            },
            "presentation_id": "c2-p-outline",
            "presentation_version": "17855ea53115484b4cc04addc08c5c0fa4e4ba957f5a676076d7a4d003225213",
            "stage": "outline"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "awaiting_presentation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c2-c-preparation": {
        "archived": true,
        "chapter_id": "ch 02",
        "history_path": "learning-history/ch_02.json",
        "op": "chapter_gate",
        "payload_sha256": "2f36c250cb6e60996f6ed0f43c068e09a2ea6298a832b8f595bef6cc4ee607a9",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch 02",
          "chapter_status": "awaiting_presentation",
          "current_stage": "draft",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：preparation可以。",
              "event_id": "c2-c-preparation",
              "mode": "human",
              "source_ref": "合成确认#2-preparation"
            },
            "presentation_id": "c2-p-preparation",
            "presentation_version": "df6cbf894b3be1c982c556179e330348c6ac6868d1dbd2b6a13e6578e33b3860",
            "stage": "preparation"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "awaiting_presentation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c2-c-review": {
        "archived": true,
        "chapter_id": "ch 02",
        "history_path": "learning-history/ch_02.json",
        "op": "chapter_gate",
        "payload_sha256": "5bc2648ad98997cc35eb38551a4516544424c7a0e26ba23ce4d56a512d048722",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch 02",
          "chapter_status": "awaiting_presentation",
          "current_stage": "revision",
          "last_valid_confirmation": {
            "artifact_sha256": "ae416654e026df410b8dbf3093c02504f05d5f58f6699075f23c72a0467b807d",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：review可以。",
              "event_id": "c2-c-review",
              "mode": "human",
              "source_ref": "合成确认#2-review"
            },
            "presentation_id": "c2-p-review",
            "presentation_version": "70819c0bc1d6d480e093d977364fa7122e73073c3858594e0e2b2daf577b9301",
            "stage": "review"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "awaiting_presentation",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c2-p-draft",
              "draft_presentation_version": "ac3ea94832e5165f9273b2d1cc5eef12e28835cca05ee64b8d7eb5482052dd37",
              "draft_sha256": "ae416654e026df410b8dbf3093c02504f05d5f58f6699075f23c72a0467b807d",
              "returned_sha256": "5aa41b96096fb24fb9b3d4b40cc4ee0f5a9cb9bb64f3731c45f0930482395719",
              "teacher_return_id": "c2-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c2-c-revision": {
        "archived": true,
        "chapter_id": "ch 02",
        "history_path": "learning-history/ch_02.json",
        "op": "chapter_gate",
        "payload_sha256": "60627d1bda272dd5ea4b002e827bd721facf89409d5e783fbf146fe879456aee",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch 02",
          "chapter_status": "awaiting_presentation",
          "current_stage": "final",
          "last_valid_confirmation": {
            "artifact_sha256": "864121fb138fb5927b15edae3a9cec1e42d10853405129f66866948a93a288b6",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：revision可以。",
              "event_id": "c2-c-revision",
              "mode": "human",
              "source_ref": "合成确认#2-revision"
            },
            "presentation_id": "c2-p-revision",
            "presentation_version": "9eb063b5a607641bd05cadaf853d8d502158deef65898e97e89051ba9054342b",
            "stage": "revision"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "awaiting_presentation",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c2-p-draft",
              "draft_presentation_version": "ac3ea94832e5165f9273b2d1cc5eef12e28835cca05ee64b8d7eb5482052dd37",
              "draft_sha256": "ae416654e026df410b8dbf3093c02504f05d5f58f6699075f23c72a0467b807d",
              "returned_sha256": "5aa41b96096fb24fb9b3d4b40cc4ee0f5a9cb9bb64f3731c45f0930482395719",
              "teacher_return_id": "c2-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c2-c-scope": {
        "archived": true,
        "chapter_id": "ch 02",
        "history_path": "learning-history/ch_02.json",
        "op": "chapter_gate",
        "payload_sha256": "daaead3cb8db2d56687eebcf40bde6d006ccc34357428ac5d1edf15b16758df6",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch 02",
          "chapter_status": "awaiting_presentation",
          "current_stage": "outline",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：scope可以。",
              "event_id": "c2-c-scope",
              "mode": "human",
              "source_ref": "合成确认#2-scope"
            },
            "presentation_id": "c2-p-scope",
            "presentation_version": "b805c2f3cc27c187992547536cb6f6b290785761037284c0bacbc4790d0794c4",
            "stage": "scope"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "awaiting_presentation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c2-p-draft": {
        "archived": true,
        "chapter_id": "ch 02",
        "history_path": "learning-history/ch_02.json",
        "op": "chapter_gate",
        "payload_sha256": "4ac0cdd0ef65b2b262ed5ead52dfec6ac98f8bbf7e31821f7322a7c0d8d5c340",
        "result": {
          "artifact_sha256": "ae416654e026df410b8dbf3093c02504f05d5f58f6699075f23c72a0467b807d",
          "chapter_id": "ch 02",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "draft",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：preparation可以。",
              "event_id": "c2-c-preparation",
              "mode": "human",
              "source_ref": "合成确认#2-preparation"
            },
            "presentation_id": "c2-p-preparation",
            "presentation_version": "df6cbf894b3be1c982c556179e330348c6ac6868d1dbd2b6a13e6578e33b3860",
            "stage": "preparation"
          },
          "next_action": "confirm",
          "presentation_id": "c2-p-draft",
          "presentation_version": "ac3ea94832e5165f9273b2d1cc5eef12e28835cca05ee64b8d7eb5482052dd37",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c2-p-final": {
        "archived": true,
        "chapter_id": "ch 02",
        "history_path": "learning-history/ch_02.json",
        "op": "chapter_gate",
        "payload_sha256": "7fa80cc4b935c1cb8c9c959b2898e991e1cdce6d4ebdd23b6d556d9543521d04",
        "result": {
          "artifact_sha256": "864121fb138fb5927b15edae3a9cec1e42d10853405129f66866948a93a288b6",
          "chapter_id": "ch 02",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "final",
          "last_valid_confirmation": {
            "artifact_sha256": "864121fb138fb5927b15edae3a9cec1e42d10853405129f66866948a93a288b6",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：revision可以。",
              "event_id": "c2-c-revision",
              "mode": "human",
              "source_ref": "合成确认#2-revision"
            },
            "presentation_id": "c2-p-revision",
            "presentation_version": "9eb063b5a607641bd05cadaf853d8d502158deef65898e97e89051ba9054342b",
            "stage": "revision"
          },
          "next_action": "confirm",
          "presentation_id": "c2-p-final",
          "presentation_version": "ddb3856f5da412120fdcda0c07f6c95f1012f748fc08e579cd9d9025f1b64b4b",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c2-p-draft",
              "draft_presentation_version": "ac3ea94832e5165f9273b2d1cc5eef12e28835cca05ee64b8d7eb5482052dd37",
              "draft_sha256": "ae416654e026df410b8dbf3093c02504f05d5f58f6699075f23c72a0467b807d",
              "returned_sha256": "5aa41b96096fb24fb9b3d4b40cc4ee0f5a9cb9bb64f3731c45f0930482395719",
              "teacher_return_id": "c2-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c2-p-outline": {
        "archived": true,
        "chapter_id": "ch 02",
        "history_path": "learning-history/ch_02.json",
        "op": "chapter_gate",
        "payload_sha256": "8090a8e04201209a1916ca0a89da1ffd9060ed0435f2a4ea3ae12f358f28a71a",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch 02",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "outline",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：scope可以。",
              "event_id": "c2-c-scope",
              "mode": "human",
              "source_ref": "合成确认#2-scope"
            },
            "presentation_id": "c2-p-scope",
            "presentation_version": "b805c2f3cc27c187992547536cb6f6b290785761037284c0bacbc4790d0794c4",
            "stage": "scope"
          },
          "next_action": "confirm",
          "presentation_id": "c2-p-outline",
          "presentation_version": "17855ea53115484b4cc04addc08c5c0fa4e4ba957f5a676076d7a4d003225213",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c2-p-preparation": {
        "archived": true,
        "chapter_id": "ch 02",
        "history_path": "learning-history/ch_02.json",
        "op": "chapter_gate",
        "payload_sha256": "c8523b2907bc7c27c097fd2a99ec3f4632b639d22d9068cee4bb5666451dae8e",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch 02",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "preparation",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：outline可以。",
              "event_id": "c2-c-outline",
              "mode": "human",
              "source_ref": "合成确认#2-outline"
            },
            "presentation_id": "c2-p-outline",
            "presentation_version": "17855ea53115484b4cc04addc08c5c0fa4e4ba957f5a676076d7a4d003225213",
            "stage": "outline"
          },
          "next_action": "confirm",
          "presentation_id": "c2-p-preparation",
          "presentation_version": "df6cbf894b3be1c982c556179e330348c6ac6868d1dbd2b6a13e6578e33b3860",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c2-p-review": {
        "archived": true,
        "chapter_id": "ch 02",
        "history_path": "learning-history/ch_02.json",
        "op": "chapter_gate",
        "payload_sha256": "d17e784563fed58369e4aeba81072ea53bc6a2ca6ea5b06bbc2352e244b0c982",
        "result": {
          "artifact_sha256": "ae416654e026df410b8dbf3093c02504f05d5f58f6699075f23c72a0467b807d",
          "chapter_id": "ch 02",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "review",
          "last_valid_confirmation": {
            "artifact_sha256": "ae416654e026df410b8dbf3093c02504f05d5f58f6699075f23c72a0467b807d",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：draft可以。",
              "event_id": "c2-c-draft",
              "mode": "human",
              "source_ref": "合成确认#2-draft"
            },
            "presentation_id": "c2-p-draft",
            "presentation_version": "ac3ea94832e5165f9273b2d1cc5eef12e28835cca05ee64b8d7eb5482052dd37",
            "stage": "draft"
          },
          "next_action": "confirm",
          "presentation_id": "c2-p-review",
          "presentation_version": "70819c0bc1d6d480e093d977364fa7122e73073c3858594e0e2b2daf577b9301",
          "project_id": "syn-r562",
          "returned_sha256": "5aa41b96096fb24fb9b3d4b40cc4ee0f5a9cb9bb64f3731c45f0930482395719",
          "status": "awaiting_confirmation",
          "teacher_return_id": "c2-return",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c2-p-draft",
              "draft_presentation_version": "ac3ea94832e5165f9273b2d1cc5eef12e28835cca05ee64b8d7eb5482052dd37",
              "draft_sha256": "ae416654e026df410b8dbf3093c02504f05d5f58f6699075f23c72a0467b807d",
              "returned_sha256": "5aa41b96096fb24fb9b3d4b40cc4ee0f5a9cb9bb64f3731c45f0930482395719",
              "teacher_return_id": "c2-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c2-p-revision": {
        "archived": true,
        "chapter_id": "ch 02",
        "history_path": "learning-history/ch_02.json",
        "op": "chapter_gate",
        "payload_sha256": "7c80a1aced494a2e2220169d16915ccd6d97e2625777e6084a5c24415accea28",
        "result": {
          "artifact_sha256": "864121fb138fb5927b15edae3a9cec1e42d10853405129f66866948a93a288b6",
          "chapter_id": "ch 02",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "revision",
          "last_valid_confirmation": {
            "artifact_sha256": "ae416654e026df410b8dbf3093c02504f05d5f58f6699075f23c72a0467b807d",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：review可以。",
              "event_id": "c2-c-review",
              "mode": "human",
              "source_ref": "合成确认#2-review"
            },
            "presentation_id": "c2-p-review",
            "presentation_version": "70819c0bc1d6d480e093d977364fa7122e73073c3858594e0e2b2daf577b9301",
            "stage": "review"
          },
          "next_action": "confirm",
          "presentation_id": "c2-p-revision",
          "presentation_version": "9eb063b5a607641bd05cadaf853d8d502158deef65898e97e89051ba9054342b",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c2-p-draft",
              "draft_presentation_version": "ac3ea94832e5165f9273b2d1cc5eef12e28835cca05ee64b8d7eb5482052dd37",
              "draft_sha256": "ae416654e026df410b8dbf3093c02504f05d5f58f6699075f23c72a0467b807d",
              "returned_sha256": "5aa41b96096fb24fb9b3d4b40cc4ee0f5a9cb9bb64f3731c45f0930482395719",
              "teacher_return_id": "c2-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c2-p-scope": {
        "archived": true,
        "chapter_id": "ch 02",
        "history_path": "learning-history/ch_02.json",
        "op": "chapter_gate",
        "payload_sha256": "8e592ba0e08f8befa15ddd3ce6df1f08e246592949c728c0a551a8c48a7622af",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch 02",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "scope",
          "last_valid_confirmation": null,
          "next_action": "confirm",
          "presentation_id": "c2-p-scope",
          "presentation_version": "b805c2f3cc27c187992547536cb6f6b290785761037284c0bacbc4790d0794c4",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c2-return": {
        "archived": true,
        "chapter_id": "ch 02",
        "history_path": "learning-history/ch_02.json",
        "op": "chapter_gate",
        "payload_sha256": "55c2a7b42364b42cc5d3f6110ca16d57745247a4dc93017cc80abcac4b327998",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch 02",
          "chapter_status": "awaiting_presentation",
          "current_stage": "review",
          "last_valid_confirmation": {
            "artifact_sha256": "ae416654e026df410b8dbf3093c02504f05d5f58f6699075f23c72a0467b807d",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：draft可以。",
              "event_id": "c2-c-draft",
              "mode": "human",
              "source_ref": "合成确认#2-draft"
            },
            "presentation_id": "c2-p-draft",
            "presentation_version": "ac3ea94832e5165f9273b2d1cc5eef12e28835cca05ee64b8d7eb5482052dd37",
            "stage": "draft"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "returned_sha256": "5aa41b96096fb24fb9b3d4b40cc4ee0f5a9cb9bb64f3731c45f0930482395719",
          "status": "awaiting_presentation",
          "teacher_return_id": "c2-return",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c2-p-draft",
              "draft_presentation_version": "ac3ea94832e5165f9273b2d1cc5eef12e28835cca05ee64b8d7eb5482052dd37",
              "draft_sha256": "ae416654e026df410b8dbf3093c02504f05d5f58f6699075f23c72a0467b807d",
              "returned_sha256": "5aa41b96096fb24fb9b3d4b40cc4ee0f5a9cb9bb64f3731c45f0930482395719",
              "teacher_return_id": "c2-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c3-c-draft": {
        "event": {
          "action": "confirm",
          "actor_role": "author",
          "author_quote": "合成：draft可以。",
          "chapter_id": "ch03",
          "event_id": "c3-c-draft",
          "mode": "human",
          "op": "chapter_gate",
          "presentation_id": "c3-p-draft",
          "presentation_version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a",
          "source_ref": "合成确认#3-draft",
          "stage": "draft"
        },
        "op": "chapter_gate",
        "payload_sha256": "4cb10be8f71eb92b3f65e16f5c3a632994a1bcddfd5770501a388c795d5f77b8",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch03",
          "chapter_status": "await_teacher_return",
          "current_stage": "review",
          "last_valid_confirmation": {
            "artifact_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：draft可以。",
              "event_id": "c3-c-draft",
              "mode": "human",
              "source_ref": "合成确认#3-draft"
            },
            "presentation_id": "c3-p-draft",
            "presentation_version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a",
            "stage": "draft"
          },
          "next_action": "teacher_return",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "await_teacher_return",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c3-c-final": {
        "event": {
          "action": "confirm",
          "actor_role": "author",
          "author_quote": "定稿。",
          "chapter_id": "ch03",
          "decision": "accept_final_version",
          "event_id": "c3-c-final",
          "mode": "human",
          "op": "chapter_gate",
          "presentation_id": "c3-p-final",
          "presentation_version": "86c86fdecc7b61de0703ab44d1652ec960ff5e168abe5a411fb15523f7e8f5ca",
          "source_ref": "合成确认#3-final",
          "stage": "final"
        },
        "op": "chapter_gate",
        "payload_sha256": "5a572253cac6e3591b1b89a3b604492914c40571e31b3ec9aa63c497af86a7fa",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch03",
          "chapter_status": "final_confirmation_recorded",
          "current_stage": null,
          "last_valid_confirmation": {
            "artifact_sha256": "ef7eadfb474b3fbf3a18c1d7091ce0a14e99118fe4ab4b9d54412019d2fbb97d",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "定稿。",
              "decision": "accept_final_version",
              "event_id": "c3-c-final",
              "mode": "human",
              "source_ref": "合成确认#3-final"
            },
            "presentation_id": "c3-p-final",
            "presentation_version": "86c86fdecc7b61de0703ab44d1652ec960ff5e168abe5a411fb15523f7e8f5ca",
            "stage": "final"
          },
          "next_action": "record_existing_author_gate",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "final_confirmation_recorded",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c3-p-draft",
              "draft_presentation_version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a",
              "draft_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
              "returned_sha256": "e01cc958cee3e26b39879999d7e2677503e56d5dbb5b0baff2b451c9a48f40ed",
              "teacher_return_id": "c3-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c3-c-outline": {
        "event": {
          "action": "confirm",
          "actor_role": "author",
          "author_quote": "合成：outline可以。",
          "chapter_id": "ch03",
          "event_id": "c3-c-outline",
          "mode": "human",
          "op": "chapter_gate",
          "presentation_id": "c3-p-outline",
          "presentation_version": "6475cdef048b45f754d1dabdd2df967de355ac4ad578cb24e11fef2530d0fdb5",
          "source_ref": "合成确认#3-outline",
          "stage": "outline"
        },
        "op": "chapter_gate",
        "payload_sha256": "22fe889243c32e565fc7cd467b0c91d70a407ef6225e48c433061f1900d585de",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch03",
          "chapter_status": "awaiting_presentation",
          "current_stage": "preparation",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：outline可以。",
              "event_id": "c3-c-outline",
              "mode": "human",
              "source_ref": "合成确认#3-outline"
            },
            "presentation_id": "c3-p-outline",
            "presentation_version": "6475cdef048b45f754d1dabdd2df967de355ac4ad578cb24e11fef2530d0fdb5",
            "stage": "outline"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "awaiting_presentation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c3-c-preparation": {
        "event": {
          "action": "confirm",
          "actor_role": "author",
          "author_quote": "合成：preparation可以。",
          "chapter_id": "ch03",
          "event_id": "c3-c-preparation",
          "mode": "human",
          "op": "chapter_gate",
          "presentation_id": "c3-p-preparation",
          "presentation_version": "c108b7374676676220ac3e6160eca290d682d1d832fc1232a2b9ee80540a761e",
          "source_ref": "合成确认#3-preparation",
          "stage": "preparation"
        },
        "op": "chapter_gate",
        "payload_sha256": "25165fbbfe735941e64f759927f17cc71543adab0f902ff011a27750e7dd22ef",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch03",
          "chapter_status": "awaiting_presentation",
          "current_stage": "draft",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：preparation可以。",
              "event_id": "c3-c-preparation",
              "mode": "human",
              "source_ref": "合成确认#3-preparation"
            },
            "presentation_id": "c3-p-preparation",
            "presentation_version": "c108b7374676676220ac3e6160eca290d682d1d832fc1232a2b9ee80540a761e",
            "stage": "preparation"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "awaiting_presentation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c3-c-review": {
        "event": {
          "action": "confirm",
          "actor_role": "author",
          "author_quote": "合成：review可以。",
          "chapter_id": "ch03",
          "event_id": "c3-c-review",
          "mode": "human",
          "op": "chapter_gate",
          "presentation_id": "c3-p-review",
          "presentation_version": "99d462500b151f23de27a6e3a59d475deaac36b040fe94bfe0ed7df6a30554ef",
          "source_ref": "合成确认#3-review",
          "stage": "review"
        },
        "op": "chapter_gate",
        "payload_sha256": "6cc32cc9733b7aa1bbbbf9f5c6a11aefc1b5e5127c5807912cdd932f739a5464",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch03",
          "chapter_status": "awaiting_presentation",
          "current_stage": "revision",
          "last_valid_confirmation": {
            "artifact_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：review可以。",
              "event_id": "c3-c-review",
              "mode": "human",
              "source_ref": "合成确认#3-review"
            },
            "presentation_id": "c3-p-review",
            "presentation_version": "99d462500b151f23de27a6e3a59d475deaac36b040fe94bfe0ed7df6a30554ef",
            "stage": "review"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "awaiting_presentation",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c3-p-draft",
              "draft_presentation_version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a",
              "draft_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
              "returned_sha256": "e01cc958cee3e26b39879999d7e2677503e56d5dbb5b0baff2b451c9a48f40ed",
              "teacher_return_id": "c3-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c3-c-revision": {
        "event": {
          "action": "confirm",
          "actor_role": "author",
          "author_quote": "合成：revision可以。",
          "chapter_id": "ch03",
          "event_id": "c3-c-revision",
          "mode": "human",
          "op": "chapter_gate",
          "presentation_id": "c3-p-revision",
          "presentation_version": "de9666d721bc27b7129c79a980d251ddeb104e3c6b1a1f4d71f2c2dbba8042e6",
          "source_ref": "合成确认#3-revision",
          "stage": "revision"
        },
        "op": "chapter_gate",
        "payload_sha256": "ac184b93ef7d59dd5532915cc95ea9909d6fb732790d89f7a34f6659b105918d",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch03",
          "chapter_status": "awaiting_presentation",
          "current_stage": "final",
          "last_valid_confirmation": {
            "artifact_sha256": "ef7eadfb474b3fbf3a18c1d7091ce0a14e99118fe4ab4b9d54412019d2fbb97d",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：revision可以。",
              "event_id": "c3-c-revision",
              "mode": "human",
              "source_ref": "合成确认#3-revision"
            },
            "presentation_id": "c3-p-revision",
            "presentation_version": "de9666d721bc27b7129c79a980d251ddeb104e3c6b1a1f4d71f2c2dbba8042e6",
            "stage": "revision"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "awaiting_presentation",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c3-p-draft",
              "draft_presentation_version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a",
              "draft_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
              "returned_sha256": "e01cc958cee3e26b39879999d7e2677503e56d5dbb5b0baff2b451c9a48f40ed",
              "teacher_return_id": "c3-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c3-c-scope": {
        "event": {
          "action": "confirm",
          "actor_role": "author",
          "author_quote": "合成：scope可以。",
          "chapter_id": "ch03",
          "event_id": "c3-c-scope",
          "mode": "human",
          "op": "chapter_gate",
          "presentation_id": "c3-p-scope",
          "presentation_version": "ded87665dd3fa153d67d6089a74e2774c17598cef0d737924a5555df5bf82f9b",
          "source_ref": "合成确认#3-scope",
          "stage": "scope"
        },
        "op": "chapter_gate",
        "payload_sha256": "9574ff03bd0314075bfd9197ff0f16b4b2ed986dcd770d157239055a952639a1",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch03",
          "chapter_status": "awaiting_presentation",
          "current_stage": "outline",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：scope可以。",
              "event_id": "c3-c-scope",
              "mode": "human",
              "source_ref": "合成确认#3-scope"
            },
            "presentation_id": "c3-p-scope",
            "presentation_version": "ded87665dd3fa153d67d6089a74e2774c17598cef0d737924a5555df5bf82f9b",
            "stage": "scope"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "status": "awaiting_presentation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c3-p-draft": {
        "event": {
          "action": "present",
          "artifact_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
          "chapter_id": "ch03",
          "content": {
            "chars": 500,
            "sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e"
          },
          "event_id": "c3-p-draft",
          "op": "chapter_gate",
          "source_ref": "合成展示#3-draft",
          "stage": "draft"
        },
        "op": "chapter_gate",
        "payload_sha256": "9d97b9dbea4708a01f0cb8058ab3dcd6c1f753af5e0c99eab1c3f9c7b1c650fa",
        "result": {
          "artifact_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
          "chapter_id": "ch03",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "draft",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：preparation可以。",
              "event_id": "c3-c-preparation",
              "mode": "human",
              "source_ref": "合成确认#3-preparation"
            },
            "presentation_id": "c3-p-preparation",
            "presentation_version": "c108b7374676676220ac3e6160eca290d682d1d832fc1232a2b9ee80540a761e",
            "stage": "preparation"
          },
          "next_action": "confirm",
          "presentation_id": "c3-p-draft",
          "presentation_version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c3-p-final": {
        "event": {
          "action": "present",
          "artifact_sha256": "ef7eadfb474b3fbf3a18c1d7091ce0a14e99118fe4ab4b9d54412019d2fbb97d",
          "chapter_id": "ch03",
          "content": {
            "chars": 580,
            "sha256": "ef7eadfb474b3fbf3a18c1d7091ce0a14e99118fe4ab4b9d54412019d2fbb97d"
          },
          "event_id": "c3-p-final",
          "op": "chapter_gate",
          "source_ref": "合成展示#3-final",
          "stage": "final"
        },
        "op": "chapter_gate",
        "payload_sha256": "2ce58f28f241c07fb1c70351cbaa1763a052e50a6e9c342c9abb450496bf0bc6",
        "result": {
          "artifact_sha256": "ef7eadfb474b3fbf3a18c1d7091ce0a14e99118fe4ab4b9d54412019d2fbb97d",
          "chapter_id": "ch03",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "final",
          "last_valid_confirmation": {
            "artifact_sha256": "ef7eadfb474b3fbf3a18c1d7091ce0a14e99118fe4ab4b9d54412019d2fbb97d",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：revision可以。",
              "event_id": "c3-c-revision",
              "mode": "human",
              "source_ref": "合成确认#3-revision"
            },
            "presentation_id": "c3-p-revision",
            "presentation_version": "de9666d721bc27b7129c79a980d251ddeb104e3c6b1a1f4d71f2c2dbba8042e6",
            "stage": "revision"
          },
          "next_action": "confirm",
          "presentation_id": "c3-p-final",
          "presentation_version": "86c86fdecc7b61de0703ab44d1652ec960ff5e168abe5a411fb15523f7e8f5ca",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c3-p-draft",
              "draft_presentation_version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a",
              "draft_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
              "returned_sha256": "e01cc958cee3e26b39879999d7e2677503e56d5dbb5b0baff2b451c9a48f40ed",
              "teacher_return_id": "c3-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c3-p-outline": {
        "event": {
          "action": "present",
          "chapter_id": "ch03",
          "content": {
            "chars": 19,
            "sha256": "2028d8eabb74e49e1eed1644cefe7ffc3fb17c9f8e3b1a2dc4a9532ac58f8ca0"
          },
          "event_id": "c3-p-outline",
          "op": "chapter_gate",
          "source_ref": "合成展示#3-outline",
          "stage": "outline"
        },
        "op": "chapter_gate",
        "payload_sha256": "e0f041d67374c13543747c4f11f32b38c92ad85102355a717bc392567acf7b61",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch03",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "outline",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：scope可以。",
              "event_id": "c3-c-scope",
              "mode": "human",
              "source_ref": "合成确认#3-scope"
            },
            "presentation_id": "c3-p-scope",
            "presentation_version": "ded87665dd3fa153d67d6089a74e2774c17598cef0d737924a5555df5bf82f9b",
            "stage": "scope"
          },
          "next_action": "confirm",
          "presentation_id": "c3-p-outline",
          "presentation_version": "6475cdef048b45f754d1dabdd2df967de355ac4ad578cb24e11fef2530d0fdb5",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c3-p-preparation": {
        "event": {
          "action": "present",
          "chapter_id": "ch03",
          "content": {
            "chars": 23,
            "sha256": "e84cb4ca2f24ced6f068fbe649f889ef444c363fdfbc29ef311e8cd53f2ef11f"
          },
          "event_id": "c3-p-preparation",
          "op": "chapter_gate",
          "source_ref": "合成展示#3-preparation",
          "stage": "preparation"
        },
        "op": "chapter_gate",
        "payload_sha256": "35a28b267541d02c2a59a9034a15650e82b450232b861b096068a330952a4bb3",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch03",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "preparation",
          "last_valid_confirmation": {
            "artifact_sha256": null,
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：outline可以。",
              "event_id": "c3-c-outline",
              "mode": "human",
              "source_ref": "合成确认#3-outline"
            },
            "presentation_id": "c3-p-outline",
            "presentation_version": "6475cdef048b45f754d1dabdd2df967de355ac4ad578cb24e11fef2530d0fdb5",
            "stage": "outline"
          },
          "next_action": "confirm",
          "presentation_id": "c3-p-preparation",
          "presentation_version": "c108b7374676676220ac3e6160eca290d682d1d832fc1232a2b9ee80540a761e",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c3-p-review": {
        "event": {
          "action": "present",
          "chapter_id": "ch03",
          "content": {
            "chars": 18,
            "sha256": "3bd9bdd10eb8b8efdf902589c3aaf4d652c6134f1f66e376051b08c2154e6e22"
          },
          "event_id": "c3-p-review",
          "op": "chapter_gate",
          "source_ref": "合成展示#3-review",
          "stage": "review",
          "teacher_return_id": "c3-return"
        },
        "op": "chapter_gate",
        "payload_sha256": "829e5947d67c154e2d0f341eea3fa18c24a7acf31549282c6feae2f9338d15b8",
        "result": {
          "artifact_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
          "chapter_id": "ch03",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "review",
          "last_valid_confirmation": {
            "artifact_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：draft可以。",
              "event_id": "c3-c-draft",
              "mode": "human",
              "source_ref": "合成确认#3-draft"
            },
            "presentation_id": "c3-p-draft",
            "presentation_version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a",
            "stage": "draft"
          },
          "next_action": "confirm",
          "presentation_id": "c3-p-review",
          "presentation_version": "99d462500b151f23de27a6e3a59d475deaac36b040fe94bfe0ed7df6a30554ef",
          "project_id": "syn-r562",
          "returned_sha256": "e01cc958cee3e26b39879999d7e2677503e56d5dbb5b0baff2b451c9a48f40ed",
          "status": "awaiting_confirmation",
          "teacher_return_id": "c3-return",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c3-p-draft",
              "draft_presentation_version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a",
              "draft_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
              "returned_sha256": "e01cc958cee3e26b39879999d7e2677503e56d5dbb5b0baff2b451c9a48f40ed",
              "teacher_return_id": "c3-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c3-p-revision": {
        "event": {
          "action": "present",
          "artifact_sha256": "ef7eadfb474b3fbf3a18c1d7091ce0a14e99118fe4ab4b9d54412019d2fbb97d",
          "chapter_id": "ch03",
          "content": {
            "chars": 580,
            "sha256": "ef7eadfb474b3fbf3a18c1d7091ce0a14e99118fe4ab4b9d54412019d2fbb97d"
          },
          "event_id": "c3-p-revision",
          "op": "chapter_gate",
          "source_ref": "合成展示#3-revision",
          "stage": "revision"
        },
        "op": "chapter_gate",
        "payload_sha256": "f8ff7998191d2559e5a9523e498678c733354275ec3bffc1b22c1a4887f2de91",
        "result": {
          "artifact_sha256": "ef7eadfb474b3fbf3a18c1d7091ce0a14e99118fe4ab4b9d54412019d2fbb97d",
          "chapter_id": "ch03",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "revision",
          "last_valid_confirmation": {
            "artifact_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：review可以。",
              "event_id": "c3-c-review",
              "mode": "human",
              "source_ref": "合成确认#3-review"
            },
            "presentation_id": "c3-p-review",
            "presentation_version": "99d462500b151f23de27a6e3a59d475deaac36b040fe94bfe0ed7df6a30554ef",
            "stage": "review"
          },
          "next_action": "confirm",
          "presentation_id": "c3-p-revision",
          "presentation_version": "de9666d721bc27b7129c79a980d251ddeb104e3c6b1a1f4d71f2c2dbba8042e6",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c3-p-draft",
              "draft_presentation_version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a",
              "draft_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
              "returned_sha256": "e01cc958cee3e26b39879999d7e2677503e56d5dbb5b0baff2b451c9a48f40ed",
              "teacher_return_id": "c3-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c3-p-scope": {
        "event": {
          "action": "present",
          "chapter_id": "ch03",
          "content": {
            "chars": 17,
            "sha256": "c0de6682c5137655f313786685d577098992072afe1d0cf4612c41f691c35a9a"
          },
          "event_id": "c3-p-scope",
          "op": "chapter_gate",
          "source_ref": "合成展示#3-scope",
          "stage": "scope"
        },
        "op": "chapter_gate",
        "payload_sha256": "2fb225d45330e5c40eb62b9e4d6989137da193acd766fe32d06ce6cad2330de6",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch03",
          "chapter_status": "awaiting_confirmation",
          "current_stage": "scope",
          "last_valid_confirmation": null,
          "next_action": "confirm",
          "presentation_id": "c3-p-scope",
          "presentation_version": "ded87665dd3fa153d67d6089a74e2774c17598cef0d737924a5555df5bf82f9b",
          "project_id": "syn-r562",
          "status": "awaiting_confirmation",
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "c3-return": {
        "event": {
          "action": "teacher_return",
          "chapter_id": "ch03",
          "draft_presentation_id": "c3-p-draft",
          "draft_presentation_version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a",
          "draft_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
          "event_id": "c3-return",
          "op": "chapter_gate",
          "returned_text": {
            "chars": 560,
            "sha256": "e01cc958cee3e26b39879999d7e2677503e56d5dbb5b0baff2b451c9a48f40ed"
          },
          "source_ref": "合成回传#3",
          "teacher_name": "合成教师"
        },
        "op": "chapter_gate",
        "payload_sha256": "f582ff6f8f6b9353e157aec26d4254d511ba1aad266abb76fc854df80302663f",
        "result": {
          "artifact_sha256": null,
          "chapter_id": "ch03",
          "chapter_status": "awaiting_presentation",
          "current_stage": "review",
          "last_valid_confirmation": {
            "artifact_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
            "confirmation": {
              "actor_role": "author",
              "author_quote": "合成：draft可以。",
              "event_id": "c3-c-draft",
              "mode": "human",
              "source_ref": "合成确认#3-draft"
            },
            "presentation_id": "c3-p-draft",
            "presentation_version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a",
            "stage": "draft"
          },
          "next_action": "present",
          "presentation_id": null,
          "presentation_version": null,
          "project_id": "syn-r562",
          "returned_sha256": "e01cc958cee3e26b39879999d7e2677503e56d5dbb5b0baff2b451c9a48f40ed",
          "status": "awaiting_presentation",
          "teacher_return_id": "c3-return",
          "valid_teacher_returns": [
            {
              "draft_presentation_id": "c3-p-draft",
              "draft_presentation_version": "762f80c8a3abde933c72b48a3bf45632142d1653be84264a18f144580b7d528a",
              "draft_sha256": "62af82c18fbc38b5f26503afad3517a7d9a7315e7c5f76756b8e2fe5b0b2843e",
              "returned_sha256": "e01cc958cee3e26b39879999d7e2677503e56d5dbb5b0baff2b451c9a48f40ed",
              "teacher_return_id": "c3-return"
            }
          ],
          "workflow_policy": {
            "basis": "project",
            "event_id": "cfg",
            "frozen": true,
            "teacher_handoff": "user_return",
            "visual_required": false
          }
        },
        "run_id": null
      },
      "cfg": {
        "event": {
          "action": "configure",
          "actor_role": "author",
          "author_quote": "合成：这本不看图，初稿交教师。",
          "event_id": "cfg",
          "mode": "human",
          "op": "chapter_gate",
          "source_ref": "合成消息#1",
          "teacher_handoff": "user_return",
          "visual_required": false
        },
        "op": "chapter_gate",
        "payload_sha256": "c3826f0ac0777b3498f39ebd822f872123b70ac9f732aa7fa65da31e240d148f",
        "result": {
          "chapter_workflow_policy": {
            "actor_role": "author",
            "author_quote": "合成：这本不看图，初稿交教师。",
            "event_id": "cfg",
            "mode": "human",
            "source_ref": "合成消息#1",
            "teacher_handoff": "user_return",
            "visual_required": false
          },
          "next_action": "present",
          "project_id": "syn-r562"
        },
        "run_id": null
      }
    },
    "learning_runs": {}
  },
  "project_id": "syn-r562",
  "revision": 48,
  "schema_version": 1
}
```
<!-- NOVEL_WORKSHOP_LEARNING_END -->
