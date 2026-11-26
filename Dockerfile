FROM mambaorg/micromamba:1.5.8
WORKDIR /app
COPY --chown=$MAMBA_USER:$MAMBA_USER requirements.txt .
RUN micromamba install -y -n base -c conda-forge python=3.11 streamlit pandas plotly cadquery && micromamba clean --all --yes
COPY --chown=$MAMBA_USER:$MAMBA_USER app.py README.md ./
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0"]
