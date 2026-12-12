
            end_session_button = st.button("End Workout", key="end_session_button", width="stretch")
            if end_session_button:
                _end_workout(exercise)

        if workout_started:
            st.divider()
            _render_live_metrics(st.session_state.get("exercise_type", "N/A"))

    render_hero(workout_started, st.session_state.get("username"))

    if st.session_state.get("audio_to_play"):
        autoplay_audio(
            st.session_state.audio_to_play,
            st.session_state.get("coach_feedback"),
        )

    render_coach_bubble(st.session_state.get("coach_feedback", ""))

    if not workout_started:
        render_idle_panel()
    else:
        exercise = st.session_state.get("exercise_type", "Workout")
        render_live_banner(
            exercise,
            st.session_state.get("camera_live", False),
            elapsed_label(st.session_state.get("workout_started_at")),
        )
        # Initialize the webcam component safely. The STUN configuration in
        # _get_rtc_configuration() is required for WebRTC connectivity on
        # hosted deployments; optional TURN credentials can be added in Secrets.
        try:
            context = webrtc_streamer(
                key="formiq-exercise-camera",
                mode=WebRtcMode.SENDRECV,
                video_processor_factory=VideoProcessorClass,
                rtc_configuration=_get_rtc_configuration(),
                media_stream_constraints={
                    "video": True,
                    "audio": False,
                },
                async_processing=True,
            )

            camera_live = bool(context.state.playing)
            st.session_state.camera_live = camera_live

            # Update the workout metrics only after the WebRTC component
            # has been created successfully.
            sync_metrics_update(context)

            if camera_live:
                time.sleep(0.1)
                st.rerun()

        except Exception as exc:
            # Keep the rest of FormIQ usable if the browser/WebRTC component
            # cannot initialize. The full traceback is written to app logs.
            logger.exception("FormIQ webcam initialization failed")
            st.session_state.camera_live = False
            st.error(
                "The camera could not be initialized. Check the app logs for "
                "the detailed error, and make sure camera permission is allowed "
                "in your browser."
            )

        inject_webrtc_styles()

    user_id = st.session_state.get("user_id", 0)

    if isinstance(user_id, int):
        st.divider()
        history_title, history_action = st.columns([4, 1])
        history_title.markdown("#### Workout History")
        if history_action.button(
            "Reset",
            key="reset_workout_history",
            help="Delete all workout history for this account.",
            type="secondary",
            width="stretch",
        ):
            _reset_workout_history(user_id)

        history_rows = get_users_exercises(user_id)

        arr = [
            {
                "Exercise": row['exercise_name'],
                "Reps": row['reps'],
                "Sets": row['sets'],
                "Time (sec)": row['time'],
                "Date": row['created_at']
            }
            for row in history_rows
        ]

        df = pd.DataFrame(arr)

        if not df.empty:
            df["Date"] = pd.to_datetime(df["Date"]).dt.date
            agg_df = df.groupby(["Exercise", "Date"]).agg({
                "Reps": 'sum',
                "Sets": "sum",
                "Time (sec)": "sum"
            }).reset_index()
            agg_df.index += 1
            agg_df["Time (sec)"] = agg_df["Time (sec)"].round(1)

            table_tab, trend_tab = st.tabs(["Log", "Trends"])
            with table_tab:
                st.dataframe(agg_df, width="stretch", hide_index=False)
            with trend_tab:
                chart_df = agg_df.copy()
                chart_df["Date"] = pd.to_datetime(chart_df["Date"])
                st.bar_chart(chart_df, x="Date", y="Reps", color="Exercise", width="stretch")
        else:
            render_history_empty()


if __name__ == "__main__":
    main()
